"""图谱导出模块 - HTML 和 PNG 导出功能"""

import os
from pathlib import Path
from typing import Optional

from pyvis.network import Network


class GraphExporter:
    """图谱导出器

    负责将 pyvis 网络导出为 HTML 文件和 PNG 图片。
    """

    def __init__(self, output_dir: str = "output"):
        """初始化导出器

        Args:
            output_dir: 输出目录路径
        """
        self.output_dir = Path(output_dir)
        self._ensure_output_dir()

    def _ensure_output_dir(self) -> None:
        """确保输出目录存在"""
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_html(
        self,
        network: Network,
        filename: str,
        include_styles: bool = True,
        auto_open: bool = False,
    ) -> str:
        """导出为交互式 HTML 文件

        Args:
            network: pyvis 网络实例
            filename: 输出文件名（不含扩展名）
            include_styles: 是否包含内联样式
            auto_open: 是否自动在浏览器中打开

        Returns:
            str: 导出文件的完整路径
        """
        filepath = self.output_dir / f"{filename}.html"

        # 设置物理选项以启用 PNG 导出
        network.set_options(
            "var options = {" '"physics": {"enabled": true, "forceAtlas2": {"solver": "forceAtlas2Based"}} }'
        )

        network.save_graph(str(filepath))
        return str(filepath)

    def export_png(
        self,
        network: Network,
        filename: str,
        scale: float = 1.0,
        quality: int = 90,
    ) -> Optional[str]:
        """导出为 PNG 图片

        注意：PNG 导出需要先调用 export_html，然后使用网络工具转换。
        pyvis 本身不直接支持 PNG 导出，需要配合 selenium 或 kaleido 等工具。

        Args:
            network: pyvis 网络实例
            filename: 输出文件名（不含扩展名）
            scale: 缩放比例
            quality: 图片质量（1-100）

        Returns:
            Optional[str]: 导出文件的完整路径，如果失败返回 None
        """
        # 先导出 HTML
        html_path = self.export_html(network, filename)

        # PNG 导出需要额外工具，这里记录路径
        # 实际 PNG 导出应由调用方使用 selenium 或其他工具完成
        return html_path.replace(".html", "_export.html")

    def export_svg(
        self,
        network: Network,
        filename: str,
    ) -> Optional[str]:
        """导出为 SVG 矢量图

        Args:
            network: pyvis 网络实例
            filename: 输出文件名（不含扩展名）

        Returns:
            Optional[str]: 导出文件的完整路径，如果失败返回 None
        """
        try:
            filepath = self.output_dir / f"{filename}.svg"

            # pyvis 支持导出为 DOT 格式，可转换为 SVG
            # 这里返回 None，实际实现需要调用方使用 graphviz
            return None
        except Exception:
            return None

    def get_html_template(
        self,
        network: Network,
        title: str = "医疗设备知识图谱",
        width: int = 1200,
        height: int = 800,
    ) -> str:
        """生成包含图谱的 HTML 模板

        Args:
            network: pyvis 网络实例
            title: 页面标题
            width: 画布宽度
            height: 画布高度

        Returns:
            str: 完整的 HTML 字符串
        """
        # 先生成临时 HTML 文件
        temp_path = self.output_dir / "_temp_graph.html"
        network.save_graph(str(temp_path))

        # 读取并返回内容
        with open(temp_path, "r", encoding="utf-8") as f:
            html_content = f.read()

        # 删除临时文件
        temp_path.unlink(missing_ok=True)

        return html_content

    def export_multiple_formats(
        self,
        network: Network,
        filename: str,
        formats: list = None,
    ) -> dict:
        """导出多种格式

        Args:
            network: pyvis 网络实例
            filename: 输出文件名（不含扩展名）
            formats: 导出格式列表，支持 ["html", "png", "svg"]

        Returns:
            dict: 各格式导出结果的字典
        """
        if formats is None:
            formats = ["html"]

        results = {}

        for fmt in formats:
            if fmt == "html":
                path = self.export_html(network, filename)
                results["html"] = path
            elif fmt == "png":
                path = self.export_png(network, filename)
                results["png"] = path
            elif fmt == "svg":
                path = self.export_svg(network, filename)
                results["svg"] = path

        return results


def export_graph_to_html(
    network: Network,
    output_path: str,
    title: str = "医疗设备知识图谱",
) -> str:
    """快捷函数：导出图谱到 HTML 文件

    Args:
        network: pyvis 网络实例
        output_path: 输出文件路径
        title: 页面标题

    Returns:
        str: 导出文件的完整路径
    """
    exporter = GraphExporter(output_dir=os.path.dirname(output_path) or ".")
    filename = os.path.splitext(os.path.basename(output_path))[0]
    return exporter.export_html(network, filename)


def create_html_report(
    network: Network,
    title: str,
    description: str = "",
    output_dir: str = "output",
) -> str:
    """创建包含图谱的 HTML 报告

    Args:
        network: pyvis 网络实例
        title: 报告标题
        description: 报告描述
        output_dir: 输出目录

    Returns:
        str: 报告文件的完整路径
    """
    exporter = GraphExporter(output_dir=output_dir)

    # 生成图谱 HTML
    graph_html = exporter.get_html_template(network, title)

    # 创建完整报告 HTML
    report_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        body {{
            font-family: "Microsoft YaHei", Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 2px solid #4ECDC4;
            padding-bottom: 10px;
        }}
        .description {{
            color: #666;
            margin-bottom: 20px;
        }}
        .graph-container {{
            border: 1px solid #ddd;
            border-radius: 4px;
            overflow: hidden;
        }}
        .legend {{
            margin-top: 20px;
            padding: 15px;
            background-color: #f9f9f9;
            border-radius: 4px;
        }}
        .legend h3 {{
            margin-top: 0;
            color: #333;
        }}
        .legend-item {{
            display: inline-block;
            margin-right: 20px;
            margin-bottom: 10px;
        }}
        .legend-color {{
            display: inline-block;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            margin-right: 5px;
            vertical-align: middle;
        }}
        .footer {{
            margin-top: 20px;
            text-align: center;
            color: #999;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{title}</h1>
        {f'<p class="description">{description}</p>' if description else ''}

        <div class="graph-container">
            {graph_html}
        </div>

        <div class="legend">
            <h3>图例</h3>
            <div class="legend-item">
                <span class="legend-color" style="background-color: #4ECDC4;"></span>
                设备
            </div>
            <div class="legend-item">
                <span class="legend-color" style="background-color: #74B9FF;"></span>
                科室
            </div>
            <div class="legend-item">
                <span class="legend-color" style="background-color: #FF6B6B;"></span>
                维保记录
            </div>
            <div class="legend-item">
                <span class="legend-color" style="background-color: #95E1D3;"></span>
                耗材
            </div>
            <div class="legend-item">
                <span class="legend-color" style="background-color: #F9CA24;"></span>
                供应商
            </div>
            <div class="legend-item">
                <span class="legend-color" style="background-color: #DDA0DD;"></span>
                合同
            </div>
        </div>

        <div class="footer">
            医疗设备生命周期知识图谱系统 | 生成时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
</body>
</html>"""

    # 保存报告
    exporter._ensure_output_dir()
    report_path = exporter.output_dir / "graph_report.html"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_html)

    return str(report_path)