"""
批量测试所有模型

遍历 API 支持的所有模型，逐一进行对话测试，并生成测试报告。

使用方法:
    python -m api_test.test_all_models
    
    或直接运行:
    python api_test/test_all_models.py
"""

import os
import sys
import json
import time
from datetime import datetime

# 解决 Windows 命令行编码问题
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# 确保可以导入同级模块
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from api_test.config import get_api_config
from api_test.list_models import get_model_ids
from api_test.test_chat import test_chat


# 测试用的问题列表
TEST_PROMPTS = [
    "你好，请用一句话介绍一下你自己。",
]


def test_all_models(prompts=None, save_results=True):
    """
    批量测试所有可用模型
    
    Args:
        prompts: 测试问题列表，如果为 None 则使用默认问题
        save_results: 是否保存测试结果到文件
        
    Returns:
        dict: 测试结果汇总
    """
    if prompts is None:
        prompts = TEST_PROMPTS
    
    config = get_api_config()
    
    print("=" * 60)
    print("  FlowAPI 批量模型测试工具")
    print("=" * 60)
    print(f"API 地址: {config['base_url']}")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    print()
    
    # 获取所有模型
    print("[INFO] 正在获取模型列表...")
    model_ids = get_model_ids()
    
    if not model_ids:
        print("[ERROR] 无法获取模型列表，测试终止")
        return None
    
    print(f"[OK] 发现 {len(model_ids)} 个模型")
    print()
    
    # 测试结果统计
    results = {
        'timestamp': datetime.now().isoformat(),
        'base_url': config['base_url'],
        'total_models': len(model_ids),
        'tested_models': 0,
        'successful': 0,
        'failed': 0,
        'details': []
    }
    
    # 逐个测试模型
    for i, model_id in enumerate(model_ids, 1):
        print()
        print(f"{'='*60}")
        print(f"  [{i}/{len(model_ids)}] 测试模型: {model_id}")
        print(f"{'='*60}")
        
        model_results = {
            'model': model_id,
            'tests': []
        }
        
        model_success = True
        
        for prompt in prompts:
            result = test_chat(model_name=model_id, prompt=prompt)
            
            if result:
                model_results['tests'].append(result)
                if not result.get('success'):
                    model_success = False
            else:
                model_results['tests'].append({
                    'success': False,
                    'prompt': prompt,
                    'error': 'no_result'
                })
                model_success = False
        
        results['tested_models'] += 1
        if model_success:
            results['successful'] += 1
            print(f"\n[OK] 模型 {model_id} 测试通过")
        else:
            results['failed'] += 1
            print(f"\n[FAILED] 模型 {model_id} 测试失败")
        
        results['details'].append(model_results)
        
        # 避免请求过快
        if i < len(model_ids):
            time.sleep(1)
    
    # 打印测试汇总
    print()
    print("=" * 60)
    print("  测试结果汇总")
    print("=" * 60)
    print(f"  总模型数:   {results['total_models']}")
    print(f"  测试模型数: {results['tested_models']}")
    print(f"  成功:       {results['successful']} [OK]")
    print(f"  失败:       {results['failed']} [FAILED]")
    print(f"  成功率:     {results['successful']/results['tested_models']*100:.1f}%" if results['tested_models'] > 0 else "  成功率:     N/A")
    print("=" * 60)
    
    # 打印成功的模型列表
    if results['successful'] > 0:
        print()
        print("[OK] 可用模型列表:")
        for detail in results['details']:
            if all(t.get('success') for t in detail['tests']):
                print(f"   - {detail['model']}")
    
    # 打印失败的模型列表
    if results['failed'] > 0:
        print()
        print("[FAILED] 不可用/异常模型列表:")
        for detail in results['details']:
            if not all(t.get('success') for t in detail['tests']):
                error_msg = ''
                for t in detail['tests']:
                    if not t.get('success'):
                        error_msg = t.get('message', t.get('error', 'unknown'))[:50]
                        break
                print(f"   - {detail['model']}: {error_msg}")
    
    # 保存结果到文件
    if save_results:
        results_dir = os.path.join(os.path.dirname(__file__), 'results')
        os.makedirs(results_dir, exist_ok=True)
        
        # 使用时间戳命名文件
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        result_file = os.path.join(results_dir, f'test_results_{timestamp}.json')
        
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print()
        print(f"[FILE] 详细结果已保存到: {result_file}")
        
        # 同时保存一份最新结果的副本
        latest_file = os.path.join(results_dir, 'test_results_latest.json')
        with open(latest_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
    
    return results


if __name__ == '__main__':
    test_all_models()