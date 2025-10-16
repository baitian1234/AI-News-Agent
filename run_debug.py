#!/usr/bin/env python3
"""
快速运行调试脚本
"""

import subprocess
import sys
import os

def main():
    print("🚀 启动报告生成调试...")

    # 确保在正确的目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    try:
        # 运行调试脚本
        result = subprocess.run([sys.executable, "debug_report_generation.py"],
                            capture_output=True, text=True, encoding='utf-8')

        print("📋 调试输出:")
        print(result.stdout)

        if result.stderr:
            print("❌ 错误信息:")
            print(result.stderr)

        if result.returncode == 0:
            print("✅ 调试完成!")
            print("\n📁 请检查以下文件:")
            print("  - output/debug_report.md (生成的调试报告)")
            print("  - debug_output/ (AI调试信息目录)")
        else:
            print(f"❌ 调试失败，退出码: {result.returncode}")

    except Exception as e:
        print(f"❌ 运行调试脚本时出错: {e}")

if __name__ == "__main__":
    main()