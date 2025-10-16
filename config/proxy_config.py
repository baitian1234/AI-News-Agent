#!/usr/bin/env python3
"""
代理配置模块
避免循环导入问题
"""

import yaml
import os
from typing import Dict, Any

# 全局代理配置变量
_proxy_config = None

def load_proxy_config(config_path: str = "config/apis.yaml") -> Dict[str, Any]:
    """加载代理配置"""
    global _proxy_config

    if _proxy_config is not None:
        return _proxy_config

    try:
        # 构建完整的配置文件路径
        if not os.path.isabs(config_path):
            # 如果是相对路径，从项目根目录开始
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(current_dir)
            config_path = os.path.join(project_root, config_path)

        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        _proxy_config = config.get('proxy', {})
        return _proxy_config

    except Exception as e:
        print(f"⚠️ 代理配置加载失败: {e}")
        _proxy_config = {'enabled': False}
        return _proxy_config

def get_proxy_config() -> Dict[str, Any]:
    """获取代理配置"""
    if _proxy_config is None:
        return load_proxy_config()
    return _proxy_config