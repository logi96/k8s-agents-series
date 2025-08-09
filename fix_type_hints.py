#!/usr/bin/env python3
"""
Python 3.9+ 호환성을 위한 타입 힌트 수정 스크립트

Phase 4-A: 테스트 안정성 향상 - 첫 번째 실패 원인 해결
"""

import os
import re
from pathlib import Path

def fix_type_hints_in_file(file_path: Path) -> bool:
    """파일의 타입 힌트를 Python 3.9 호환 문법으로 수정"""
    if not file_path.exists() or file_path.suffix != '.py':
        return False
    
    try:
        content = file_path.read_text(encoding='utf-8')
        original_content = content
        
        # Union 타입 import 확인 및 추가
        if 'from typing import' in content and 'Union' not in content:
            # 기존 typing import에 Union 추가
            content = re.sub(
                r'from typing import ([^)\n]+)',
                lambda m: f'from typing import {m.group(1)}, Union' if 'Union' not in m.group(1) else m.group(0),
                content
            )
        elif 'from typing import' not in content and ('str |' in content or 'list[' in content or 'dict[' in content):
            # 새로운 typing import 추가
            if 'from typing import Any' in content:
                content = content.replace('from typing import Any', 'from typing import Any, Dict, List, Optional, Union')
            else:
                # 적절한 위치에 import 추가
                import_lines = []
                if 'from typing import Any' in content:
                    content = content.replace('from typing import Any', 'from typing import Any, Dict, List, Optional, Union')
                else:
                    # import 블록 찾아서 추가
                    lines = content.split('\n')
                    import_added = False
                    for i, line in enumerate(lines):
                        if line.startswith('from typing import'):
                            if 'Union' not in line:
                                lines[i] = line.rstrip() + ', Dict, List, Optional, Union'
                            import_added = True
                            break
                        elif line.startswith('from dataclasses import') and not import_added:
                            lines.insert(i, 'from typing import Any, Dict, List, Optional, Union')
                            import_added = True
                            break
                    content = '\n'.join(lines)
        
        # 타입 힌트 패턴 수정
        patterns = [
            # str | None -> Optional[str]
            (r'\bstr \| None\b', 'Optional[str]'),
            # int | None -> Optional[int]
            (r'\bint \| None\b', 'Optional[int]'),
            # float | None -> Optional[float]
            (r'\bfloat \| None\b', 'Optional[float]'),
            # bool | None -> Optional[bool]
            (r'\bbool \| None\b', 'Optional[bool]'),
            # datetime | None -> Optional[datetime]
            (r'\bdatetime \| None\b', 'Optional[datetime]'),
            # dict[str, Any] | None -> Optional[Dict[str, Any]]
            (r'\bdict\[([^]]+)\] \| None\b', r'Optional[Dict[\1]]'),
            # list[str] -> List[str]
            (r'\blist\[([^]]+)\]\b', r'List[\1]'),
            # dict[str, Any] -> Dict[str, Any]
            (r'\bdict\[([^]]+)\]\b', r'Dict[\1]'),
            # Any | None -> Optional[Any]
            (r'\bAny \| None\b', 'Optional[Any]'),
        ]
        
        # 패턴 적용
        for pattern, replacement in patterns:
            content = re.sub(pattern, replacement, content)
        
        # 변경사항이 있으면 파일 업데이트
        if content != original_content:
            file_path.write_text(content, encoding='utf-8')
            print(f"✅ 수정 완료: {file_path.relative_to(Path.cwd())}")
            return True
        else:
            print(f"ℹ️  변경 없음: {file_path.relative_to(Path.cwd())}")
            return False
            
    except Exception as e:
        print(f"❌ 오류 발생: {file_path} - {e}")
        return False

def main():
    """메인 실행 함수"""
    print("=" * 60)
    print("Python 3.9+ 호환성을 위한 타입 힌트 수정")
    print("Phase 4-A: 테스트 안정성 향상 - 첫 번째 실패 원인 해결")
    print("=" * 60)
    print()
    
    project_root = Path(__file__).parent
    agents_dir = project_root / "agents"
    
    if not agents_dir.exists():
        print("❌ agents 디렉토리를 찾을 수 없습니다.")
        return
    
    # 수정할 파일들 목록
    files_to_fix = [
        "agents/shared/data_models.py",
        "agents/shared/k8s_models.py",
        "agents/shared/orchestrator.py",
        "agents/shared/execution_engine.py",
    ]
    
    fixed_count = 0
    
    for file_path_str in files_to_fix:
        file_path = project_root / file_path_str
        if fix_type_hints_in_file(file_path):
            fixed_count += 1
    
    print()
    print("=" * 60)
    print(f"수정 완료: {fixed_count}개 파일")
    print("이제 테스트를 다시 실행해보세요: uv run pytest --tb=short -x")
    print("=" * 60)

if __name__ == "__main__":
    main()