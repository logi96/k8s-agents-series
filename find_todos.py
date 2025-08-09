#!/usr/bin/env python3
"""
간단한 스크립트로 TODO, FIXME, XXX 패턴을 찾습니다.
"""

import os
import re
import sys
from pathlib import Path

def find_todo_patterns():
    """코드베이스에서 TODO/FIXME/XXX 패턴 찾기"""
    
    # 현재 디렉토리
    root_dir = Path(__file__).parent
    
    # 검색할 패턴들
    patterns = [
        (re.compile(r'TODO', re.IGNORECASE), 'TODO'),
        (re.compile(r'FIXME', re.IGNORECASE), 'FIXME'),
        (re.compile(r'XXX', re.IGNORECASE), 'XXX'),
        (re.compile(r'HACK', re.IGNORECASE), 'HACK'),
        (re.compile(r'BUG', re.IGNORECASE), 'BUG'),
        (re.compile(r'NOTE', re.IGNORECASE), 'NOTE'),
        (re.compile(r'WARNING', re.IGNORECASE), 'WARNING'),
    ]
    
    # 검색할 파일 확장자
    include_extensions = {'.py', '.md', '.yaml', '.yml', '.json', '.toml', '.txt', '.sh'}
    
    # 제외할 디렉토리
    exclude_dirs = {'__pycache__', '.git', '.pytest_cache', 'node_modules', '.venv', 'venv', 'third-party'}
    
    results = []
    
    # 파일 순회
    for file_path in root_dir.rglob('*'):
        # 디렉토리 제외
        if any(part in exclude_dirs for part in file_path.parts):
            continue
            
        # 파일 확장자 체크
        if file_path.is_file() and file_path.suffix in include_extensions:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    
                for line_num, line in enumerate(lines, 1):
                    for pattern, pattern_name in patterns:
                        if pattern.search(line):
                            # 상대 경로로 변환
                            relative_path = file_path.relative_to(root_dir)
                            
                            results.append({
                                'file': str(relative_path),
                                'line': line_num,
                                'pattern': pattern_name,
                                'content': line.strip(),
                                'context': line.strip()[:200]  # 처음 200자만
                            })
                            
            except Exception as e:
                print(f"Error reading {file_path}: {e}")
                continue
    
    return results

def print_results(results):
    """결과를 체계적으로 출력"""
    
    # 패턴별로 그룹화
    by_pattern = {}
    for result in results:
        pattern = result['pattern']
        if pattern not in by_pattern:
            by_pattern[pattern] = []
        by_pattern[pattern].append(result)
    
    total_items = len(results)
    print(f"\n🔍 Found {total_items} TODO/FIXME/XXX items in the codebase\n")
    print("="*80)
    
    # 패턴별 출력
    for pattern in ['TODO', 'FIXME', 'XXX', 'HACK', 'BUG', 'NOTE', 'WARNING']:
        if pattern in by_pattern:
            items = by_pattern[pattern]
            print(f"\n📋 {pattern} items: {len(items)}")
            print("-" * 40)
            
            for item in items[:20]:  # 상위 20개만 출력
                print(f"📁 {item['file']}:{item['line']}")
                print(f"   {item['context']}")
                print()
            
            if len(items) > 20:
                print(f"   ... and {len(items) - 20} more {pattern} items\n")
    
    # 파일별 통계
    print("\n📊 Summary by file type:")
    print("-" * 40)
    by_extension = {}
    for result in results:
        ext = Path(result['file']).suffix
        if ext not in by_extension:
            by_extension[ext] = 0
        by_extension[ext] += 1
    
    for ext, count in sorted(by_extension.items(), key=lambda x: x[1], reverse=True):
        print(f"{ext or 'no_ext'}: {count} items")

if __name__ == "__main__":
    results = find_todo_patterns()
    print_results(results)