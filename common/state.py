"""全局应用状态容器（单例）"""


class AppState:
    """由 main.py 在 lifespan 中初始化，各模块通过 get_app_state() 获取"""

    def __init__(self):
        self.rag_service = None
        self.agent_engine = None
        self.llm_client = None
        self.entity_linker = None
        self.mysql_repo = None
        self.neo4j_repo = None
        self.chat_logger = None
        self.neo4j_manager = None
        self.kmap_mysql_repo = None
        self.graph_service = None
        self.relation_service = None


_app_state = AppState()


def get_app_state() -> AppState:
    """获取全局应用状态"""
    return _app_state
