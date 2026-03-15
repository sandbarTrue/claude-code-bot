#!/usr/bin/env python3
"""
测试飞书画板解析器 - 改进版本
"""

import pytest

pytest.skip(
    "Feishu doc parsing is deprecated; parser tests are not maintained",
    allow_module_level=True,
)

from app.biz.lark_doc_parsers.parsers.whiteboard_parser import (
    WhiteboardNodeProcessor,
)


def load_sample_whiteboard_data() -> List[dict]:
    """从 JSON 文件加载示例画板数据"""
    try:
        with open(
            "/data00/home/shihu/agent_workspace/lark-code-bot/app/biz/lark_doc_parsers/docs/whiteboard.json",
            "r",
            encoding="utf-8",
        ) as f:
            data = json.load(f)
        return data.get("data", {}).get("nodes", [])
    except Exception as e:
        print(f"加载示例数据失败: {e}")
        return []


def test_data_extraction():
    """测试数据提取功能"""
    print("=== 测试数据提取功能 ===")

    nodes_data = load_sample_whiteboard_data()
    if not nodes_data:
        print("无法加载示例数据")
        return

    print(f"加载了 {len(nodes_data)} 个节点")

    # 显示几个示例节点
    for i, node in enumerate(nodes_data[:3]):
        print(f"\n节点 {i+1}:")
        print(f"  ID: {node.get('id')}")
        print(f"  类型: {node.get('type')}")
        if "text" in node and node["text"]:
            if "data" in node["text"] and isinstance(node["text"]["data"], list):
                for text_item in node["text"]["data"]:
                    if "text" in text_item:
                        print(f"  文本: {text_item['text']}")
        if "composite_shape" in node:
            print(f"  形状: {node['composite_shape']}")
        if "connector" in node:
            print(f"  连接线: {node['connector']}")


def test_processor():
    """测试 WhiteboardNodeProcessor"""
    print("\n=== 测试 WhiteboardNodeProcessor ===")

    nodes_data = load_sample_whiteboard_data()
    if not nodes_data:
        print("无法加载示例数据")
        return

    processor = WhiteboardNodeProcessor(nodes_data)

    # 测试流程图节点提取
    flowchart_nodes = processor.get_flowchart_nodes()
    print(f"流程图节点数量: {len(flowchart_nodes)}")

    # 测试连接关系提取
    connections = processor.get_node_connections()
    print(f"连接关系数量: {len(connections)}")
    for start_id, conn_list in connections.items():
        print(f"  {start_id} -> {len(conn_list)} 个连接")
        for conn in conn_list:
            print(f"    -> {conn['to']} (标签: '{conn['label']}')")

    # 生成 Mermaid 图表
    mermaid_chart = processor.generate_mermaid_flowchart()
    print(f"\n生成的 Mermaid 流程图长度: {len(mermaid_chart)} 字符")
    print("\n前 500 个字符:")
    print(mermaid_chart[:500] + "..." if len(mermaid_chart) > 500 else mermaid_chart)

    # 生成完整 Markdown
    full_markdown = processor.generate_markdown()
    print(f"\n完整 Markdown 长度: {len(full_markdown)} 字符")

    return full_markdown


def test_text_extraction():
    """测试文本提取功能"""
    print("\n=== 测试文本提取功能 ===")

    nodes_data = load_sample_whiteboard_data()
    if not nodes_data:
        return

    processor = WhiteboardNodeProcessor(nodes_data)

    # 找到有文本的节点
    text_nodes = []
    for node in nodes_data:
        text = processor.get_node_text(node)
        if text:
            text_nodes.append((node.get("id"), node.get("type"), text))

    print(f"找到 {len(text_nodes)} 个有文本的节点:")
    for node_id, node_type, text in text_nodes[:10]:  # 显示前10个
        print(f"  {node_id} ({node_type}): {text}")


def save_test_results(markdown_content: str):
    """保存测试结果"""
    try:
        with open(
            "/data00/home/shihu/agent_workspace/lark-code-bot/app/biz/lark_doc_parsers/tests/whiteboard_mermaid_v2.md",
            "w",
            encoding="utf-8",
        ) as f:
            f.write("# 画板解析测试 - V2\n\n")
            f.write("## 测试时间\n")
            f.write(f"{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("## 生成的 Mermaid 图表\n\n")
            f.write(markdown_content)
            f.write("\n\n## 说明\n")
            f.write(
                "这是一个基于 JSON 数据直接解析的测试结果，展示了从飞书画板数据到 Mermaid 图表的转换过程。\n"
            )

        print("\n结果已保存到 tests/whiteboard_mermaid_v2.md")
    except Exception as e:
        print(f"保存结果失败: {e}")


async def main():
    """主测试函数"""
    print("开始测试飞书画板解析器 V2...")

    # 测试数据提取
    test_data_extraction()

    # 测试文本提取
    test_text_extraction()

    # 测试处理器
    markdown_content = test_processor()

    # 保存结果
    if markdown_content:
        save_test_results(markdown_content)

    print("\n测试完成!")


if __name__ == "__main__":
    asyncio.run(main())
