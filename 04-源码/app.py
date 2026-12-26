import os, secrets, threading, webbrowser, sys, logging
from config import Config,DATA,ROOT
from storage import log_dir,serve_local
from flask import g,Flask,abort,flash,redirect,request,session,render_template
from flask_login import LoginManager,login_user,logout_user,current_user,login_required
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError
from models import Account,Member,db,Alert,Inspection,STATUS,KINDS
from datetime import date
import re
from hashlib import sha256

def create_app(demos=True):
    DATA.mkdir(exist_ok=True,parents=True)
    (DATA/'media').mkdir(exist_ok=True)
    key=DATA/'secret'
    if not key.exists(): key.write_bytes(secrets.token_bytes(40))
    app=Flask(__name__)
    app.config.from_object(Config)
    # Only version shared UI files. Never cache private records, uploads or HTML.
    static=ROOT/'static'
    versions={f.relative_to(static).as_posix():sha256(f.read_bytes()).hexdigest()[:16]
              for folder in (static,static/'field',static/'vendor')
              for f in folder.iterdir() if f.suffix in ('.css','.js','.svg')}

    @app.template_global()
    def asset(name):
        return f'/static/{name}?v={versions[name]}'

    app.secret_key=key.read_bytes()
    db.init_app(app)
    lm=LoginManager(app)
    lm.login_view='/login'
    lm.login_message=None
    from routes import bp
    app.register_blueprint(bp)
    from control import install
    from operations import ops, extend_demo
    from insights import insights
    from console import console
    from livestock import ledger
    from miniapp import miniapp
    app.register_blueprint(ops)
    app.register_blueprint(insights)
    app.register_blueprint(console)
    app.register_blueprint(ledger)
    app.register_blueprint(miniapp)
    with app.app_context():
        db.create_all()
        from migrations import upgrade_schema
        upgrade_schema()
        if demos:
            from seed import seed,ensure_portals,ensure_peers,ensure_content
            seed()
            ensure_portals()
            ensure_peers()
            ensure_content()
            extend_demo()

    @lm.user_loader
    def user(id):
        m=db.session.get(Member,int(id))
        u=db.session.get(Account,int(id))
        if not u or u.disabled or (m and not m.active): return None
        return u

    @app.before_request
    def csrf():
        # 小程序 JSON 接口使用签名 token 鉴权，不依赖浏览器会话与 CSRF 令牌。
        if request.blueprint=='miniapp': return
        if request.endpoint=='static': return
        if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
        if request.endpoint=='ops.ingest': return
        if request.method=='POST' and not secrets.compare_digest(
            request.headers.get('X-CSRF-Token') or request.form.get('csrf',''),session['csrf']):
            abort(400,'页面已过期，请刷新重试')

    install(app)

    @app.after_request
    def cache(response):
        if request.endpoint!='static':
            response.headers['Cache-Control']='private, no-store'
        elif (response.status_code==200 and request.args.get('v') and
              request.args['v']==versions.get(request.view_args['filename'])):
            response.headers['Cache-Control']='public, max-age=31536000, immutable'
        response.headers['X-Content-Type-Options']='nosniff'
        return response

    @app.context_processor
    def common():
        pending=0
        if hasattr(g,'owner') and getattr(g,'portal','')!='admin':
            pending=Alert.query.join(Inspection).filter(Inspection.owner==g.owner,
                Alert.state.in_(['pending','watch'])).count()
        return dict(today=date.today(),status=STATUS,kinds=KINDS,pending=pending,
            platform_admin=getattr(g,'portal','')=='admin',csrf=session.get('csrf',''))

    @app.route('/login',methods=['GET','POST'])
    @app.route('/register',methods=['GET','POST'])
    def login():
        signup=request.path=='/register'
        if current_user.is_authenticated: return redirect('/')
        if request.method=='POST':
            username=request.form.get('login','').strip()
            password=request.form.get('password','')
            u=Account.query.filter_by(login=username).first()
            if signup:
                if not re.fullmatch(r'[\w.-]{3,32}',username) or not 8<=len(password)<=100:
                    flash('账号需 3–32 个字符，密码需 8–100 位','error')
                    return render_template('login.html',signup=True)
                if u:
                    flash('账号已存在，请更换名称','error')
                    return render_template('login.html',signup=True)
                u=Account(login=username,name=username[:30],farm=request.form.get('farm','').strip()[:40] or '我的养殖场')
                u.set_password(password)
                db.session.add(u)
                db.session.commit()
            m=db.session.get(Member,u.id) if u else None
            if not u or not u.verify(password) or (m and not m.active):
                flash('账号或密码不正确','error')
            elif u.disabled:
                flash('账号已停用，请联系平台管理员','error')
            else:
                session.clear()
                login_user(u)
                g.signed_in=True
                go='/admin' if u.platform else '/'
                if request.accept_mimetypes.best=='application/json':
                    return dict(ok=True,go=go)
                return redirect(go)
        return render_template('login.html',signup=signup)

    @app.post('/logout')
    def logout():
        logout_user()
        session.clear()
        return redirect('/login')

    @app.route('/account',methods=['GET','POST'])
    @login_required
    def profile():
        if request.method=='POST':
            name=request.form.get('name','').strip()
            farm=request.form.get('farm','').strip()
            password=request.form.get('password','')
            if not name or not farm or len(name)>30 or len(farm)>40:
                raise ValueError('请检查姓名和养殖场名称')
            if password:
                if not current_user.verify(request.form.get('old','')) or not 8<=len(password)<=100:
                    raise ValueError('原密码错误或新密码长度不符合要求')
                current_user.set_password(password)
            current_user.name=name
            if g.role=='admin': current_user.farm=farm
            db.session.commit()
            flash('账号信息已更新')
            return redirect('/account')
        return render_template('account.html',title='个人中心')

    @app.errorhandler(IntegrityError)
    @app.errorhandler(StaleDataError)
    @app.errorhandler(ValueError)
    @app.errorhandler(413)
    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    def fail(e):
        db.session.rollback()
        code=getattr(e,'code',400) if not isinstance(e,(IntegrityError,StaleDataError)) else 400
        msg={403:'当前角色没有此操作权限',413:'本次文件合计超过 300 MB',404:'找不到页面或无权访问'}.get(code)
        msg=msg or (str(e) if isinstance(e,ValueError) else '页面已过期或记录重复，请刷新后重试')
        if request.headers.get('X-CSRF-Token') or request.path.startswith('/api/mp/'): return dict(error=msg),code
        return render_template('error.html',msg=msg,title='操作提示'),code
    return app

def main():
    logs=log_dir()
    logging.basicConfig(filename=logs/'新版运行.log',encoding='utf8',level=logging.INFO)
    print('数据目录',DATA,'\n日志目录',logs,flush=True)
    if DATA!=ROOT/'data' and not os.environ.get('FARM_DATA'):
        print('当前使用本机用户目录保存数据。移动项目时请一并备份此目录。',flush=True)
    start=int(os.getenv('PORT','5000'))
    if not 1<=start<=65535: raise ValueError('端口范围为 1 至 65535')
    # 默认仅监听本机回环地址。加 --lan（或双击“小程序联调服务.bat”）才监听局域网，供手机真机预览小程序。
    lan='--lan' in sys.argv
    app=create_app()
    with serve_local(app,start,'0.0.0.0' if lan else '127.0.0.1') as server:
        url=f'http://127.0.0.1:{server.server_port}/'
        print('  散养鸡生长状态健康监测系统    '+url,flush=True)
        if lan:
            import socket
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as probe:
                try:
                    probe.connect(('10.255.255.255',1)); address=probe.getsockname()[0]
                except OSError: address='<本机局域网IP>'
            print(f'  局域网联调已开启（手机真机预览用）  http://{address}:{server.server_port}/',flush=True)
            print('  提示：同一 Wi-Fi 下的设备可访问此服务，仅建议在可信网络临时使用。',flush=True)
        if '--no-open' not in sys.argv:
            threading.Timer(1.5,lambda:webbrowser.open(url)).start()
        server.serve_forever()

if __name__=='__main__':
    main()
