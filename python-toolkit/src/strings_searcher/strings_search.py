#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
工程字符串搜索工具
根据配置文件中的字符串列表，在指定目录中搜索所有文本文件，
记录每个字符串出现的文件路径和行号，输出到CSV文件。
"""

import os
import json
import csv
import re
import argparse
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Tuple, Pattern, Union

# 默认忽略的目录（可被配置覆盖）
DEFAULT_IGNORE_DIRS = {'.git', '.svn', '.hg', '__pycache__', 'node_modules', 'dist', 'build', 'venv', 'env'}


def load_config(config_path: str) -> Dict:
    """加载JSON配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        # 验证必要字段
        if 'strings' not in config or not isinstance(config['strings'], list):
            raise ValueError("配置缺少 'strings' 列表或格式错误")
        if 'directories' not in config or not isinstance(config['directories'], list):
            raise ValueError("配置缺少 'directories' 列表或格式错误")
        # 校验字段元素类型
        for key in ('strings', 'directories'):
            if not all(isinstance(item, str) for item in config[key]):
                raise ValueError(f"配置项 '{key}' 中的元素必须是字符串")
        # 可选字段 context_before：支持字符串或字符串列表
        context_before = config.get('context_before')
        if context_before is not None:
            if isinstance(context_before, str):
                config['context_before'] = [context_before] if context_before else []
            elif isinstance(context_before, list):
                if not all(isinstance(item, str) for item in context_before):
                    raise ValueError("配置项 'context_before' 中的元素必须是字符串")
            else:
                raise ValueError("配置项 'context_before' 必须是字符串或列表")
        # 可选字段 ignore_dirs
        ignore_dirs = config.get('ignore_dirs', [])
        if not isinstance(ignore_dirs, list) or not all(isinstance(item, str) for item in ignore_dirs):
            raise ValueError("配置项 'ignore_dirs' 必须是字符串列表")
        return config
    except Exception as e:
        raise RuntimeError(f"读取配置文件失败: {e}")


def validate_regex(strings: List[str]) -> List[str]:
    """验证正则表达式列表，返回无效的正则表达式"""
    invalid = []
    for s in strings:
        try:
            re.compile(s)
        except re.error:
            invalid.append(s)
    return invalid


def should_ignore_dir(dir_name: str, ignore_set: set) -> bool:
    """判断目录名是否应被忽略"""
    return dir_name in ignore_set


def is_binary_file(file_path: str, sample_size: int = 8192) -> bool:
    """通过读取文件开头样本判断是否为二进制文件"""
    try:
        with open(file_path, 'rb') as f:
            sample = f.read(sample_size)
        if not sample:
            return False
        if b'\x00' in sample:
            return True
        # 控制字符占比过高也视为二进制（排除常见空白字符）
        control = sum(
            1 for b in sample
            if b < 32 and b not in (9, 10, 11, 12, 13)
        )
        return control / len(sample) > 0.3
    except (PermissionError, OSError):
        # 无法读取时交由后续搜索逻辑处理并警告
        return False


def compile_matchers(patterns: List[str], use_regex: bool) -> List[Union[str, Pattern]]:
    """预编译匹配器，避免逐行重复编译正则"""
    if use_regex:
        return [re.compile(p) for p in patterns]
    return list(patterns)


def match_line(line: str, matchers: List[Union[str, Pattern]], use_regex: bool) -> List[str]:
    """返回某一行中所有匹配到的内容"""
    matched = []
    if use_regex:
        for pattern in matchers:
            match = pattern.search(line)  # type: ignore[union-attr]
            if match:
                matched.append(match.group())
    else:
        for s in matchers:
            if s in line:
                matched.append(s)
    return matched


def _iter_file_matches(file_path: str, matchers: List[Union[str, Pattern]], use_regex: bool):
    """逐行搜索文件，yield (匹配内容, 行号)"""
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line_num, line in enumerate(f, start=1):
            for matched in match_line(line, matchers, use_regex):
                yield matched, line_num


def search_in_file(
    file_path: str,
    patterns: List[Union[str, Pattern]],
    use_regex: bool = False,
) -> List[Tuple[str, int]]:
    """
    在文件中搜索所有目标字符串
    返回列表，元素为 (匹配到的字符串, 行号)
    """
    try:
        return list(_iter_file_matches(file_path, patterns, use_regex))
    except (PermissionError, OSError) as e:
        print(f"警告：无法读取文件 {file_path} - {e}")
        return []


def search_in_file_with_context(
    file_path: str,
    patterns: List[Union[str, Pattern]],
    context_before: List[Union[str, Pattern]],
    use_regex: bool = False,
) -> List[Tuple[str, int]]:
    """
    在文件中搜索所有目标字符串，并按 context_before 进行上下文过滤：
    每个 context_before 匹配行向下寻找最近的一条 strings 匹配（含同一行）。
    单次流式扫描实现，仅在存在待匹配锚点时才检测 strings。
    """
    results = []
    pending = False
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line_num, line in enumerate(f, start=1):
                if match_line(line, context_before, use_regex):
                    pending = True
                if not pending:
                    continue
                matched = match_line(line, patterns, use_regex)
                if matched:
                    results.append((matched[0], line_num))
                    pending = False
        return results
    except (PermissionError, OSError) as e:
        print(f"警告：无法读取文件 {file_path} - {e}")
        return []


def main():
    parser = argparse.ArgumentParser(description="搜索工程目录中的指定字符串")
    parser.add_argument('--config', '-c', default='config.json',
                        help="配置文件路径 (默认: config.json)")
    parser.add_argument('--output', '-o', default='search_results.csv',
                        help="输出CSV文件路径 (默认: search_results.csv)")
    parser.add_argument('--regex', '-r', action='store_true',
                        help="启用正则表达式匹配模式")
    parser.add_argument('--workers', '-w', type=int, default=min(32, (os.cpu_count() or 1) + 4),
                        help="并发搜索线程数 (默认: CPU 数+4，最多 32)")
    args = parser.parse_args()
    if args.workers < 1:
        print("错误：--workers 必须大于等于 1")
        return 1

    # 加载配置
    try:
        config = load_config(args.config)
    except RuntimeError as e:
        print(e)
        return 1

    strings = config['strings']
    directories = config['directories']
    context_before = config.get('context_before') or []

    # 如果启用正则表达式模式，提前验证正则表达式的有效性
    if args.regex:
        invalid_patterns = validate_regex(strings + context_before)
        if invalid_patterns:
            print(f"错误：以下正则表达式无效:")
            for p in invalid_patterns:
                print(f"  - {p}")
            return 1

    # 合并忽略目录：默认忽略 + 配置中指定的额外忽略
    ignore_dirs = DEFAULT_IGNORE_DIRS.union(set(config.get('ignore_dirs', [])))

    # 预编译匹配器，供所有工作线程复用
    matchers = compile_matchers(strings, args.regex)
    context_matchers = compile_matchers(context_before, args.regex)

    # 收集待搜索文件（保持目录遍历顺序，保证结果顺序确定）
    file_paths = []
    for root_dir in directories:
        if not os.path.isdir(root_dir):
            print(f"警告：目录不存在或不可访问，跳过 - {root_dir}")
            continue

        print(f"正在搜索目录: {root_dir}")
        for dirpath, dirnames, filenames in os.walk(root_dir):
            # 修改dirnames以跳过忽略的目录（原地修改影响后续遍历）
            dirnames[:] = [d for d in dirnames if not should_ignore_dir(d, ignore_dirs)]
            for filename in filenames:
                file_paths.append(os.path.join(dirpath, filename))

    # 并发搜索文件，executor.map 按输入顺序返回结果；结果流式写入 CSV，避免占用大量内存
    def search_one(file_path: str) -> List[Tuple[str, int]]:
        if is_binary_file(file_path):
            return []
        if context_matchers:
            return search_in_file_with_context(file_path, matchers, context_matchers, args.regex)
        return search_in_file(file_path, matchers, args.regex)

    try:
        with open(args.output, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['String', 'File', 'Line'])
            total_matches = 0
            if file_paths:
                with ThreadPoolExecutor(max_workers=args.workers) as executor:
                    for file_path, matches in zip(file_paths, executor.map(search_one, file_paths)):
                        for s, line_num in matches:
                            writer.writerow([s, file_path, line_num])
                            total_matches += 1
        print(f"搜索完成，结果已保存到: {args.output}")
        print(f"共找到 {total_matches} 处匹配。")
    except Exception as e:
        print(f"写入输出文件失败: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())