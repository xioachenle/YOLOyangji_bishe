"""Offline diagnostic. Run the application and both networks only in a disposable farm."""
from contextlib import closing
from datetime import datetime
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
from storage import ROOT,available_port,data_dir,log_dir

def require(ok,message):
    if not ok:
        raise RuntimeError(message)

def database(folder):
    file=folder/'farm.sqlite'
    if not file.exists():
        return '首次运行，尚未建库'
    require(file.stat().st_size>0,'已有数据库为空，请先检查备份')
    with closing(sqlite3.connect(file.as_uri()+'?mode=ro',uri=True,timeout=3)) as conn:
        require(conn.execute('PRAGMA quick_check').fetchone()==('ok',),'数据库检查未通过')
        require(conn.execute('PRAGMA foreign_key_check').fetchone() is None,'外键异常')
        names={row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        require({'account','inspection','alert','event'}<=names,'业务表不完整')
    return '只读检查通过'

def main(full):
    report=[datetime.now().strftime('%Y-%m-%d %H:%M:%S')+' 青禾牧场环境自检']
    failures=[]
    def check(name,fn):
        try:
            result=fn()
            message=f'[通过] {name}  {result or ""}'
        except Exception as error:
            failures.append(name)
            message=f'[失败] {name}  {type(error).__name__} {str(error)[:300]}'
        report.append(message)
        print(message,flush=True)
        return None if name in failures else result

    logs=check('日志目录',log_dir)
    data=check('数据目录及写入权限',data_dir)
    check('已有数据库',lambda:database(data) if data else require(False,'请先处理数据目录错误'))
    check('本机可用端口',lambda:available_port(5000))
    def resources():
        for rel in ('resources/fonts/msyh.ttc','static/app.js','static/farm.css','static/console.css',
                    'static/handbook.css','static/handbook.js','static/ushell.css','static/softnav.js','handbook.py','livestock.py',
                    'templates/meds.html','templates/deaths.html','templates/feed.html','templates/tasks.html','templates/feedback.html',
                    'templates/console/retention.html','templates/console/modelops.html','templates/console/handbook.html',
                    'templates/console/feedback.html','static/eval/stage6.json','templates/base.html','templates/nav_top.html',
                    'templates/handbook.html','templates/admin_nav.html','demo/sample.mp4','demo/cases.json',
                    'weights/bytetrack_chicken.yaml','weights/twostage_best.pt','weights/detector_best.pt',
                    'weights/classifier_best.pt','miniapp.py','miniapp/app.json','miniapp/config.js',
                    'miniapp/pages/overview/overview.js','miniapp/pages/detect/detect.js','miniapp/tools/check.js'):
            require((ROOT/rel).is_file() and (ROOT/rel).stat().st_size,rel+' 缺失或为空')
        return '字体、页面、演示数据、权重与跟踪参数'
    check('离线资源',resources)
    def ffmpeg():
        result=subprocess.run([str(ROOT/'resources/ffmpeg.exe'),'-version'],capture_output=True,
                              timeout=15,check=True)
        return result.stdout.decode('utf8','replace').splitlines()[0][:55]
    check('视频转码程序',ffmpeg)
    images=ROOT.parent/'02-数据集/images'
    def samples():
        pairs=sum(1 for p in images.glob('*.jpg') if p.with_suffix('.json').is_file())
        require(pairs==897,f'仅找到 {pairs} 对，请检查解压是否完整')
        return f'{pairs} 对'
    check('图片与标注',samples)
    with tempfile.TemporaryDirectory(prefix='farm-check-') as temp:
        os.environ['FARM_DATA']=temp
        os.environ['MPLCONFIGDIR']=str(Path(temp)/'mpl')
        def dependencies():
            output_encoding=sys.stdout.encoding
            try:
                import config,flask,flask_sqlalchemy,openpyxl,cv2,torch,ultralytics
            finally:
                if hasattr(sys.stdout,'reconfigure') and sys.stdout.encoding!=output_encoding:
                    sys.stdout.reconfigure(encoding=output_encoding,errors='replace')
            require(config.DATA==Path(temp).resolve(),'测试目录隔离失败')
            return f'Python {sys.version.split()[0]} / Torch {torch.__version__} / OpenCV {cv2.__version__}'
        check('运行依赖',dependencies)
        def web():
            from app import create_app,db,DATA
            require(DATA==Path(temp).resolve(),'测试目录隔离失败')
            app=create_app()
            def sign_in(client,name,password):
                client.get('/login')
                with client.session_transaction() as s:
                    token=s['csrf']
                return client.post('/login',data=dict(csrf=token,login=name,password=password),
                                   headers={'Accept':'application/json'})
            try:
                admin_client=app.test_client()
                r=sign_in(admin_client,'admin','admin123')
                require(r.is_json and r.json.get('go')=='/admin','平台管理员登录失败')
                nav=admin_client.get('/admin').text.split('<nav',1)[1].split('</nav>')[0]
                admin_paths=set(re.findall('href="([^"]+)"',nav))
                require(len(admin_paths)==11,'管理端菜单数异常')
                for url in admin_paths:
                    require(admin_client.get(url).status_code==200,url+' 无法访问')
                require(admin_client.get('/handbook').status_code==302,'管理端不应进入检测页面')
                c=app.test_client()
                r=sign_in(c,'demo','demo123')
                require(r.is_json and r.json.get('ok'),'临时演示用户登录失败')
                nav=c.get('/').text.split('<nav',1)[1].split('</nav>')[0]
                paths=set(re.findall('href="([^"]+)"',nav))
                require(len(paths)==30 and '/handbook' in paths and '/meds' in paths and '/tasks' in paths and '/users' not in paths and '/roles' not in paths,'用户端菜单数异常')
                for url in paths:
                    require(c.get(url).status_code==200,url+' 无法访问')
                require('今日养殖提醒' in c.get('/').text,'首页养殖提醒缺失')
                # 小程序端扩展：token 登录与总览 JSON 接口（不依赖浏览器会话）
                api=app.test_client()
                r=api.post('/api/mp/login',json=dict(login='demo',password='demo123'))
                require(r.status_code==200 and r.json.get('token'),'小程序登录接口异常')
                r=api.get('/api/mp/home',headers={'Authorization':'Bearer '+r.json['token']})
                require(r.status_code==200 and r.json.get('ok') and r.json.get('areas'),'小程序总览接口异常')
                require(api.get('/api/mp/home').status_code==401,'小程序接口未鉴权')
                return '双端登录、用户端 30 个菜单、管理端 11 个入口、小程序接口及养殖手册'
            finally:
                with app.app_context():
                    db.session.remove()
                    db.engine.dispose()
        check('临时演示库与页面',web)
        def export():
            from openpyxl import Workbook,load_workbook
            f=Path(temp)/'report.xlsx'
            book=Workbook()
            book.active.append(['巡检'])
            book.save(f)
            require(load_workbook(f).active['A1'].value=='巡检','报表读写失败')
        check('Excel 读写',export)
        if full:
            def inference(mode):
                from vision import analyze
                result=analyze(images/'sick_00770.jpg',Path(temp)/(mode+'.jpg'),mode=mode)
                require(result['objects'],'样例未检出目标')
                return f"{len(result['objects'])} 个目标"
            check('两阶段实际推理',lambda:inference('two'))
            check('单阶段实际推理',lambda:inference('single'))
    report.append(f'共 {len(report)-1} 项，失败 {len(failures)} 项。'+
                  ('请检查完整解压、目录权限和剩余空间。' if failures else '环境检查通过。'))
    print(report[-1])
    if logs:
        try:
            file=logs/'环境自检.txt'
            file.write_text('\n'.join(report)+'\n',encoding='utf-8-sig')
            print('报告已保存至',file)
        except OSError as error:
            print('无法保存报告',error)
            return 1
    return int(bool(failures))

if __name__=='__main__':
    try:
        sys.exit(main('--full' in sys.argv))
    except Exception as error:
        print('自检中断，请检查临时目录和磁盘空间。',type(error).__name__,error)
        sys.exit(1)
