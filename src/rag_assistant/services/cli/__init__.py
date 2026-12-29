"""通过 REST API 访问问答服务的命令行入口。"""

from argparse import ArgumentParser


def main() -> None:
    parser = ArgumentParser(
        prog="rag-assistant",
        description="本地知识库问答。当前为项目骨架，导入和问答命令尚未开放。",
    )
    parser.parse_args()
    parser.print_help()
