"""An explicit, reversible local reset. Never overwrites an existing backup."""
from datetime import datetime
from pathlib import Path
from config import ROOT,DATA

if __name__=='__main__':
    from storage import user_root
    if DATA not in ((ROOT/'data').resolve(),user_root(ROOT)/'data'):
        raise SystemExit('检测到自定义数据目录，请在默认环境操作。')
    print('即将备份的数据目录',DATA)
    print('请先关闭正在运行的系统。此操作会将所有账号、检测与上传资料整体移到备份目录，重新创建演示库。')
    if input('确认重建请输入 RESET，其他输入取消：').strip()!='RESET':
        raise SystemExit('已取消')
    if DATA.exists():
        dest=(ROOT.parent if DATA==ROOT/'data' else DATA.parent)/'数据备份'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        dest.parent.mkdir(exist_ok=True)
        DATA.rename(dest)
        print('原数据已备份至',dest)
    from app import create_app
    create_app()
    print('演示库已重新生成，下次启动生效。')

