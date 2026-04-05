from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import Base, SessionLocal, engine
from app.models.knowledge import KnowledgeEntry
from app.models.user import User, UserRole
from app.core.security import get_password_hash
from app.api.routers import admin, analytics, auth, carousel, conversations, meta, ws


def seed_database():
    db = SessionLocal()
    try:
        if not db.query(User).first():
            db.add(
                User(
                    username="admin",
                    email="admin@example.com",
                    phone="13800138000",
                    hashed_password=get_password_hash("admin123"),
                    role=UserRole.admin,
                    full_name="系统管理员",
                )
            )
            db.add(
                User(
                    username="agent1",
                    email="agent1@example.com",
                    phone="13800138002",
                    hashed_password=get_password_hash("agent123"),
                    role=UserRole.agent,
                    full_name="客服一号",
                    agent_display_name="售后专员-小李",
                    agent_bio="专注电子产品保修与维修咨询",
                    agent_online=False,
                )
            )
            db.add(
                User(
                    username="customer1",
                    email=None,
                    phone="13800138001",
                    hashed_password=get_password_hash("customer123"),
                    role=UserRole.customer,
                    full_name="体验客户",
                )
            )
            db.commit()
        if not db.query(KnowledgeEntry).first():
            entries = [
                KnowledgeEntry(
                    product_type=None,
                    issue_type="warranty",
                    title="保修通用说明",
                    keywords="保修,质保,保修期",
                    answer=(
                        "保修服务说明：请准备购买凭证与序列号，并告知购买时间。"
                        "全国统一客服电话：400-888-0000。"
                        "寄修地址：上海市浦东新区科技大道88号售后中心（到付拒收）。"
                        "线下网点：可在官网「服务支持-服务网点」查询就近维修点。"
                    ),
                    priority=10,
                ),
                KnowledgeEntry(
                    product_type=None,
                    issue_type="repair",
                    title="维修与寄修",
                    keywords="维修,寄修,快递",
                    answer=(
                        "维修流程：请致电 400-888-0000 报备故障，获取 RMA 单号后寄送至上述地址。"
                        "寄出前请备份数据并移除账号锁。线下维修请携带身份证与购机发票。"
                    ),
                    priority=10,
                ),
                KnowledgeEntry(
                    product_type="smartwatch",
                    issue_type="hardware",
                    title="智能手表硬件故障",
                    keywords="手表,屏幕,充电",
                    answer="智能手表若无法充电，请更换原装充电底座并检查触点。屏幕碎裂需走维修流程，可能产生费用。",
                    priority=5,
                ),
                KnowledgeEntry(
                    product_type="laptop",
                    issue_type="fault_qa",
                    title="笔记本无法开机",
                    keywords="不开机,黑屏",
                    answer="请长按电源键 15 秒放电后重试；连接电源适配器观察指示灯。仍无法开机请走保修或维修。",
                    priority=5,
                ),
                KnowledgeEntry(
                    product_type="smartphone",
                    issue_type="tutorial",
                    title="智能手机使用教学",
                    keywords="备份,重置",
                    answer="系统设置中搜索「备份与重置」可按引导备份至云空间后恢复出厂设置，操作前务必确认账号密码。",
                    priority=3,
                ),
                KnowledgeEntry(
                    product_type="earphone",
                    issue_type="other",
                    title="蓝牙耳机连接问题",
                    keywords="蓝牙,配对",
                    answer="请将耳机放入充电盒长按配对键至指示灯闪烁，在手机蓝牙中忽略设备后重新配对。",
                    priority=5,
                ),
                KnowledgeEntry(
                    product_type="tablet",
                    issue_type="warranty",
                    title="平板保修需购买时间",
                    keywords="平板,保修",
                    answer="平板保修需核对购买时间与发票。标准保修期为自购买日起 12 个月（以发票为准）。",
                    priority=5,
                ),
            ]
            db.add_all(entries)
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_database()
    yield


app = FastAPI(title="智能售后客服平台", lifespan=lifespan)

_static_root = Path(__file__).resolve().parent.parent / "static"
(_static_root / "uploads").mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(_static_root / "uploads")), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(carousel.router, prefix="/api")
app.include_router(meta.router, prefix="/api")
app.include_router(conversations.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(ws.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
