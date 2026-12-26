"""Double-click entry point. Catch failures even during application import."""
import sys
import traceback

def run():
    try:
        from app import main
        main()
    except (Exception,SystemExit) as error:
        if isinstance(error,SystemExit) and error.code in (None,0):
            return 0
        print('启动失败',type(error).__name__,str(error).splitlines()[0][:350] if str(error) else '')
        print('请确认已完整解压，检查目录权限、磁盘空间及是否已有实例，再运行“环境自检.bat”。')
        try:
            from storage import log_dir
            report=log_dir()/'启动异常.log'
            with report.open('a',encoding='utf8') as out:
                from datetime import datetime
                print(datetime.now(),file=out)
                traceback.print_exc(file=out)
            print('详细信息已保存至',report)
        except OSError:
            print('日志目录不可写，请复制到可写位置后重试。')
        return 1
    return 0

if __name__=='__main__':
    sys.exit(run())
