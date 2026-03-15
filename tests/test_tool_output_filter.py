"""工具输出过滤功能测试"""

import pytest

from app.config import settings


class TestToolOutputFilter:
    """测试工具输出过滤配置"""

    def test_filter_config_exists(self):
        """测试过滤配置是否存在"""
        assert hasattr(settings, "TOOL_OUTPUT_FILTER_CONFIG")
        assert isinstance(settings.TOOL_OUTPUT_FILTER_CONFIG, dict)

    def test_filter_config_structure(self):
        """测试过滤配置结构"""
        config = settings.TOOL_OUTPUT_FILTER_CONFIG
        required_keys = [
            "enabled",
            "filtered_tools",
            "filter_mode",
            "simplified_max_length",
        ]
        for key in required_keys:
            assert key in config, f"缺少配置项: {key}"

    def test_filtered_tools_is_list(self):
        """测试filtered_tools是列表类型"""
        config = settings.TOOL_OUTPUT_FILTER_CONFIG
        assert isinstance(config["filtered_tools"], list)

    def test_default_includes_exitplanmode(self):
        """测试默认配置包含ExitPlanMode"""
        config = settings.TOOL_OUTPUT_FILTER_CONFIG
        assert "ExitPlanMode" in config["filtered_tools"]

    def test_filter_mode_valid(self):
        """测试filter_mode是有效值"""
        config = settings.TOOL_OUTPUT_FILTER_CONFIG
        assert config["filter_mode"] in ["silent", "simplified"]

    def test_simplified_max_length_is_positive(self):
        """测试simplified_max_length是正整数"""
        config = settings.TOOL_OUTPUT_FILTER_CONFIG
        assert isinstance(config["simplified_max_length"], int)
        assert config["simplified_max_length"] > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
