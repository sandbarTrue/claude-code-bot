import json
import logging
import sys

import structlog

from app.config import settings


def get_logger(name: str):
    """获取日志记录器"""

    # 自定义友好的控制台渲染器，支持中文且不转义
    class FriendlyConsoleRenderer:
        def __call__(self, logger, method_name, event_dict):
            # 提取关键信息
            timestamp = event_dict.pop("timestamp", "")
            level = event_dict.pop("level", "").upper()
            logger_name = event_dict.pop("logger", "")
            event = event_dict.pop("event", "")

            # 获取文件名和行号信息
            filename = event_dict.pop("filename", "")
            lineno = event_dict.pop("lineno", "")

            # 构建文件位置信息
            if filename and lineno:
                location = f"{logger_name} [{filename}:{lineno}]"
            else:
                location = logger_name

            # 构建剩余字段的字符串表示
            extra_fields = []
            for key, value in event_dict.items():
                if isinstance(value, str):
                    extra_fields.append(f"{key}={value}")
                else:
                    extra_fields.append(
                        f"{key}={json.dumps(value, ensure_ascii=False)}"
                    )

            extra_str = " " + " ".join(extra_fields) if extra_fields else ""

            # 格式化输出，支持中文，包含文件名和行号
            return f"{event}{extra_str}"

    # 自定义处理器：添加文件名和行号
    def add_filename_and_lineno(logger, method_name, event_dict):
        import inspect
        import os

        # 获取调用栈信息
        try:
            # 获取调用栈，跳过当前函数
            stack = inspect.stack()
            # 查找第一个非日志相关的栈帧
            for frame_info in stack[2:]:  # 跳过当前帧和上一帧
                filename = frame_info.filename
                # 跳过日志框架自身的文件
                if (
                    "logger.py" not in filename
                    and "structlog" not in filename
                    and "logging" not in filename
                ):
                    event_dict["filename"] = os.path.basename(filename)
                    event_dict["lineno"] = frame_info.lineno
                    break
        except Exception:
            # 如果获取失败，使用默认值
            event_dict["filename"] = ""
            event_dict["lineno"] = ""
        return event_dict

    # 配置structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            add_filename_and_lineno,  # 添加文件名和行号
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            FriendlyConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # 配置标准库日志 - 使用自定义格式包含文件名和行号
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s [%(filename)s:%(lineno)d]: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper()))
    root_logger.handlers = []  # 清除默认处理器
    root_logger.addHandler(handler)

    return structlog.get_logger(name)
