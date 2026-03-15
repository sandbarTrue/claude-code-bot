import importlib
import pkgutil


def init_block_parsers() -> None:
    """初始化所有块解析器"""
    # 导入parsers模块
    from app.biz.lark_doc_parsers import parsers

    # 遍历parsers包中的所有模块
    for _, module_name, _ in pkgutil.iter_modules(parsers.__path__):
        if not module_name.startswith("test_"):  # 跳过测试模块
            full_module_name = f"{parsers.__name__}.{module_name}"
            importlib.import_module(full_module_name)
