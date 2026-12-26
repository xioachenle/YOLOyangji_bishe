"""The account owns batches and inspections. Dependent rows inherit that ownership."""
from datetime import date, datetime
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()
C, I, S = db.Column, db.Integer, db.String
STATUS = {'pending':'待复核','watch':'观察中','done':'已结案','false':'已排除'}
KINDS = {'image':'图片','video':'视频','camera':'摄像头','replay':'演示帧'}
ACTIONS = {'confirm':('pending','watch','确认异常'), 'dismiss':('pending','false','排除误报'),
           'note':('watch','watch','继续观察'), 'close':('watch','done','复查结案'),
           'reopen':('done false','pending','重新打开')}

@event.listens_for(Engine, 'connect')
def foreign_keys(conn, _):
    conn.execute('PRAGMA foreign_keys=ON')

def link(table,optional=False):
    return C(I,db.ForeignKey(table+'.id'),nullable=optional,index=True)

class Account(UserMixin,db.Model):
    id=C(I,primary_key=True)
    login=C(S(36),unique=True,nullable=False)
    password=C(S(255),nullable=False)
    name=C(S(30),nullable=False)
    farm=C(S(40),nullable=False)
    # Portal flags. platform=True marks the operator console account; farm data
    # belongs to ordinary user accounts (disabled blocks sign-in).
    platform=C(db.Boolean,default=False,nullable=False)
    disabled=C(db.Boolean,default=False,nullable=False)
    demo=C(db.Boolean,default=False,nullable=False)
    created=C(db.DateTime,default=datetime.now)
    def set_password(self,p): self.password=generate_password_hash(p)
    def verify(self,p): return check_password_hash(self.password,p)

class Batch(db.Model):
    id=C(I,primary_key=True)
    owner=link('account')
    name=C(S(40),nullable=False)
    breed=C(S(40),nullable=False)
    zone=C(S(40),nullable=False)
    entered=C(db.Date,nullable=False)
    age=C(I,nullable=False)
    size=C(I,nullable=False)
    ended=C(db.Date)
    demo=C(db.Boolean,default=False)
    readings=db.relationship('Weighing',order_by='Weighing.day',backref='batch',lazy='selectin')
    __table_args__=(db.UniqueConstraint('owner','name'),db.CheckConstraint('size>0 AND age>=0'))
    def days(self,day=None):
        return ((day or self.ended or date.today())-self.entered).days+self.age

class Weighing(db.Model):
    id=C(I,primary_key=True)
    batch_id=link('batch')
    day=C(db.Date,nullable=False)
    weights=C(db.JSON,nullable=False)
    note=C(S(400))
    demo=C(db.Boolean,default=False)
    __table_args__=(db.UniqueConstraint('batch_id','day'),)
    @property
    def avg(self): return round(sum(self.weights)/len(self.weights),1)

class Inspection(db.Model):
    id=C(I,primary_key=True)
    owner=link('account')
    batch_id=link('batch',True)
    batch=db.relationship(Batch)
    name=C(S(255),nullable=False)
    src=C(S(255),nullable=False)
    result=C(S(255),nullable=False)
    kind=C(S(10),nullable=False)
    mode=C(S(10),nullable=False)
    conf=C(db.Float,nullable=False)
    threshold=C(db.Float)
    at=C(db.DateTime,default=datetime.now,index=True,nullable=False)
    ms=C(I)
    frames=C(I)
    peak=C(I)
    total=C(I,nullable=False)
    sick=C(I,nullable=False)
    demo=C(db.Boolean,default=False)
    objects=db.relationship('Target',cascade='all, delete-orphan')
    alert=db.relationship('Alert',uselist=False,backref='record',cascade='all, delete-orphan',foreign_keys='Alert.record_id')
    __table_args__=(db.CheckConstraint('total>=sick AND sick>=0'),db.Index('ix_owner_at','owner','at'))
    @property
    def healthy(self): return self.total-self.sick
    @property
    def rate(self): return round(self.healthy/self.total*100,1) if self.total else None
    @property
    def scheme(self):
        return '单阶段' if self.mode=='single' else ('两阶段 + ByteTrack' if self.frames else '两阶段')

class Target(db.Model):
    id=C(I,primary_key=True)
    inspection_id=link('inspection')
    label=C(S(32),nullable=False)
    confidence=C(db.Float,nullable=False)
    det_conf=C(db.Float)
    track_id=C(I)
    x1=C(db.Float)
    y1=C(db.Float)
    x2=C(db.Float)
    y2=C(db.Float)

class Alert(db.Model):
    id=C(I,primary_key=True)
    record_id=C(I,db.ForeignKey('inspection.id'),unique=True,nullable=False)
    state=C(S(12),default='pending',index=True,nullable=False)
    due=C(db.Date)
    revision=C(I,nullable=False,default=1)
    __mapper_args__={'version_id_col':revision}
    events=db.relationship('Event',cascade='all, delete-orphan',order_by='Event.id')
    @property
    def level(self): return '严重' if self.record.sick>=3 else '一般'

class Event(db.Model):
    id=C(I,primary_key=True)
    alert_id=link('alert')
    action=C(S(24),nullable=False)
    actor=C(S(30),nullable=False)
    note=C(S(800),nullable=False)
    at=C(db.DateTime,default=datetime.now,nullable=False)
    due=C(db.Date)
    evidence_id=link('inspection',True)
    demo=C(db.Boolean,default=False)

def capture(owner,batch,name,kind,src,result,analysis,at=None,demo=False):
    from config import SICK
    values=analysis.copy()
    motion=values.pop('motion',None)
    threshold=values.pop('threshold',SICK)
    targets=[Target(**obj) for obj in values.pop('objects')]
    sick=sum(t.label=='sick_chicken' for t in targets)
    rec=Inspection(owner=owner,batch=batch,name=name,kind=kind,src=src,result=result,
        objects=targets,sick=sick,total=len(targets),at=at or datetime.now(),demo=demo,
        threshold=threshold if values['mode']=='two' else None,**values)
    if sick: rec.alert=Alert(state='pending')
    db.session.add(rec)
    if motion:
        db.session.flush()
        db.session.add(Motion(id=rec.id,data=motion))
    return rec



# Existing independent accounts remain owners. Only invited staff have a membership.
class Member(db.Model):
    id=C(I,db.ForeignKey('account.id'),primary_key=True)
    owner=link('account')
    role=C(S(16),nullable=False)
    active=C(db.Boolean,default=True,nullable=False)
    account=db.relationship(Account,foreign_keys=[id])

class Policy(db.Model):
    id=C(I,db.ForeignKey('account.id'),primary_key=True)
    values=C(db.JSON,nullable=False)

class Audit(db.Model):
    id=C(I,primary_key=True)
    owner=link('account')
    actor=C(S(40),nullable=False)
    at=C(db.DateTime,default=datetime.now,index=True)
    action=C(S(100))
    resource=C(S(160))

class Device(db.Model):
    id=C(I,primary_key=True)
    owner=link('account')
    batch_id=link('batch')
    batch=db.relationship(Batch)
    name=C(S(40),nullable=False)
    source=C(S(16),nullable=False)
    active=C(db.Boolean,default=True)
    digest=C(S(64))
    __table_args__=(db.UniqueConstraint('owner','name'),)

class Reading(db.Model):
    id=C(I,primary_key=True)
    device_id=link('device')
    device=db.relationship(Device)
    at=C(db.DateTime,default=datetime.now,index=True)
    values=C(db.JSON,nullable=False)
    actor=C(S(40),nullable=False)

class Motion(db.Model):
    id=C(I,db.ForeignKey('inspection.id',ondelete='CASCADE'),primary_key=True)
    data=C(db.JSON,nullable=False)

class Review(db.Model):
    id=C(I,primary_key=True)
    record_id=link('inspection')
    record=db.relationship(Inspection)
    at=C(db.DateTime,default=datetime.now)
    actor=C(S(40))
    verdict=C(S(24))
    note=C(S(500))

NOTICE_KINDS = {'farm':'养殖提醒','disease':'疫病防控','weather':'季节气象','platform':'平台公告'}
NOTICE_LEVELS = {'info':'普通','tip':'贴士','warn':'重要'}
NOTICE_AUDIENCES = {'all':'全部用户','demo':'演示账号','new':'新用户（注册 7 天内）','sleeping':'沉睡用户（30 天未活跃）','user':'指定用户'}

class Notice(db.Model):
    """Platform reminders published from the console and shown on the user portal."""
    id=C(I,primary_key=True)
    title=C(S(80),nullable=False)
    body=C(S(2000),nullable=False)
    category=C(S(16),nullable=False,default='farm')
    level=C(S(10),nullable=False,default='info')
    pinned=C(db.Boolean,default=False,nullable=False)
    active=C(db.Boolean,default=True,nullable=False)
    audience=C(S(16),nullable=False,default='all')
    user_id=C(I)
    author=C(S(40),nullable=False)
    created=C(db.DateTime,default=datetime.now,nullable=False)
    updated=C(db.DateTime,default=datetime.now,nullable=False)
    __table_args__=(db.CheckConstraint("level IN ('info','tip','warn')"),)

MED_KINDS = {'antibiotic':'抗生素','coccidiostat':'抗球虫药','herbal':'中兽药','vitamin':'营养保健','disinfect':'消毒药','other':'其他'}
REVIEW_VERDICTS = {'fp':'误报','fn':'漏检','ok':'判断一致','unsure':'待补拍'}
TASK_CATEGORIES = {'feeding':'饲喂','health':'免疫用药','clean':'消毒清洁','inspect':'巡栏巡检','weigh':'称重','other':'其他'}
DEATH_CAUSES = ['弱雏淘汰','疾病死亡','意外死亡','天气应激','其他']
FEEDBACK_KINDS = {'suggest':'功能建议','detect':'识别问题','content':'内容纠错','bug':'使用异常','other':'其他'}
FEEDBACK_STATUS = {'pending':'待处理','working':'处理中','resolved':'已解决','closed':'已关闭'}
# 参考免疫程序（日龄、名称、接种途径），仅作计划提醒，具体以当地兽医要求为准
VACCINE_PLAN = [
    ('nd-ib-7', 7, '新城疫 + 传支（H120）二联弱毒苗', '滴鼻或点眼'),
    ('ibd-14', 14, '传染性法氏囊病疫苗', '滴口或饮水'),
    ('nd-21', 21, '新城疫加强（克隆 30 / Ⅳ系）', '滴鼻点眼'),
    ('pox-30', 30, '鸡痘疫苗', '翅膀刺种'),
    ('nd-60', 60, '新城疫Ⅰ系 / 克隆Ⅰ系', '肌注'),
    ('nd-120', 120, '新支减三联 + 禽流感二联灭活苗', '皮下或肌注'),
]


class Vaccine(db.Model):
    """免疫接种记录；plan_key 非空表示完成的是系统免疫计划中的条目。"""
    id=C(I,primary_key=True)
    owner=link('account')
    batch_id=link('batch')
    batch=db.relationship('Batch')
    plan_key=C(S(24))
    vaccine=C(S(80),nullable=False)
    method=C(S(24))
    day=C(db.Date,nullable=False)
    batch_no=C(S(60))
    note=C(S(300))
    actor=C(S(40))
    created=C(db.DateTime,default=datetime.now)


class Medication(db.Model):
    """用药记录，休药期结束日由疗程与休药期天数自动推算。"""
    id=C(I,primary_key=True)
    owner=link('account')
    batch_id=link('batch')
    batch=db.relationship('Batch')
    drug=C(S(80),nullable=False)
    category=C(S(16),nullable=False,default='other')
    dose=C(S(80))
    route=C(S(24))
    start_day=C(db.Date,nullable=False)
    days=C(I,nullable=False,default=1)
    withdrawal_days=C(I,nullable=False,default=0)
    note=C(S(300))
    actor=C(S(40))
    created=C(db.DateTime,default=datetime.now)

    @property
    def end_day(self):
        from datetime import timedelta
        return self.start_day+timedelta(days=max(1,self.days)-1)

    @property
    def withdraw_until(self):
        from datetime import timedelta
        return self.end_day+timedelta(days=max(0,self.withdrawal_days))


class DeathRecord(db.Model):
    """每日死淘登记；存栏 = 入栏 - 累计死亡 - 累计淘汰。"""
    id=C(I,primary_key=True)
    owner=link('account')
    batch_id=link('batch')
    batch=db.relationship('Batch')
    day=C(db.Date,nullable=False)
    deaths=C(I,nullable=False,default=0)
    culls=C(I,nullable=False,default=0)
    cause=C(S(60))
    note=C(S(300))
    actor=C(S(40))
    created=C(db.DateTime,default=datetime.now)
    __table_args__=(db.UniqueConstraint('batch_id','day'),db.CheckConstraint('deaths>=0 AND culls>=0'))


class FeedItem(db.Model):
    """饲料库存台账。"""
    id=C(I,primary_key=True)
    owner=link('account')
    name=C(S(50),nullable=False)
    spec=C(S(30))
    unit=C(S(10),nullable=False,default='kg')
    stock=db.Column(db.Float,nullable=False,default=0)
    price=db.Column(db.Float,default=0)
    warn=db.Column(db.Float,default=0)
    note=C(S(200))
    updated=C(db.DateTime,default=datetime.now)


class FeedLog(db.Model):
    """饲料入库 / 耗料流水。"""
    id=C(I,primary_key=True)
    owner=link('account')
    feed_id=link('feed_item')
    feed=db.relationship('FeedItem')
    batch_id=link('batch',True)
    batch=db.relationship('Batch')
    day=C(db.Date,nullable=False)
    qty=db.Column(db.Float,nullable=False)
    kind=C(S(10),nullable=False,default='use')
    note=C(S(200))
    actor=C(S(40))
    created=C(db.DateTime,default=datetime.now)
    __table_args__=(db.CheckConstraint("kind IN ('in','use') AND qty>0"),)


class FarmTask(db.Model):
    """养殖任务与日程（手动任务；免疫计划、休药期、称重等自动待办按数据实时推算）。"""
    id=C(I,primary_key=True)
    owner=link('account')
    batch_id=link('batch',True)
    batch=db.relationship('Batch')
    title=C(S(80),nullable=False)
    category=C(S(16),nullable=False,default='other')
    due_date=C(db.Date,nullable=False)
    note=C(S(300))
    done=C(db.Boolean,default=False,nullable=False)
    done_at=C(db.DateTime)
    actor=C(S(40))
    created=C(db.DateTime,default=datetime.now)


class Article(db.Model):
    """养殖手册文章（由管理端维护，sections 使用结构化 JSON 保存）。"""
    id=C(I,primary_key=True)
    slug=C(S(60),unique=True,nullable=False)
    category=C(S(20),nullable=False)
    title=C(S(100),nullable=False)
    summary=C(S(400))
    minutes=C(I,default=4)
    tags=C(db.JSON)
    sections=C(db.JSON)
    tip=C(S(500))
    warn=C(S(600))
    refs=C(db.JSON)
    sort=C(I,default=0)
    active=C(db.Boolean,default=True,nullable=False)
    views=C(I,default=0,nullable=False)
    updated=C(S(20))
    created=C(db.DateTime,default=datetime.now)
    edited=C(db.DateTime,default=datetime.now)


class Feedback(db.Model):
    """用户意见反馈与平台回复工单。"""
    id=C(I,primary_key=True)
    owner=link('account')
    actor=C(S(40))
    category=C(S(16),nullable=False,default='suggest')
    title=C(S(80),nullable=False)
    body=C(S(1000),nullable=False)
    contact=C(S(60))
    status=C(S(16),nullable=False,default='pending')
    reply=C(S(1000))
    replied_by=C(S(40))
    replied_at=C(db.DateTime)
    created=C(db.DateTime,default=datetime.now,nullable=False)
    updated=C(db.DateTime,default=datetime.now,nullable=False)

class Acknowledgement(db.Model):
    id=C(I,primary_key=True)
    account=link('account')
    code=C(S(128),nullable=False)
    __table_args__=(db.UniqueConstraint('account','code'),)


class FollowUp(db.Model):
    id=C(I,primary_key=True)
    owner=link('account')
    code=C(S(128),nullable=False,index=True)
    actor=C(S(40))
    note=C(S(500))
    at=C(db.DateTime,default=datetime.now)

