#!/usr/bin/env python3
"""
테스트 안정성 향상을 위한 첫 번째 실패 테스트 실행 스크립트.

Phase 4-A: 테스트 안정성 향상 - 첫 번째 실패 테스트 확인 및 수정
"""

import subprocess
import sys
from pathlib import Path

def run_first_failed_test():
    """첫 번째 실패 테스트 실행 및 결과 분석."""
    
    # 프로젝트 루트로 이동
    project_root = Path(__file__).parent
    
    print("=" * 60)
    print("Phase 4-A: 테스트 안정성 향상 - 첫 번째 실패 테스트 분석")
    print("=" * 60)
    print()
    
    # 1단계: 전체 테스트 개요 확인
    print("1단계: 전체 테스트 상태 개요 확인")
    print("-" * 40)
    
    try:
        # pytest 단축 실행으로 전체 상황 파악
        result = subprocess.run([
            sys.executable, "-m", "pytest", 
            "--tb=no",  # traceback 없이 
            "--quiet",  # quiet 모드
            "-v"        # verbose로 테스트 이름 확인
        ], cwd=project_root, capture_output=True, text=True, timeout=60)
        
        print("테스트 실행 결과:")
        print(result.stdout)
        if result.stderr:
            print("\n에러 출력:")
            print(result.stderr)
            
    except subprocess.TimeoutExpired:
        print("⚠️ 테스트 실행이 60초 시간 초과됨")
    except Exception as e:
        print(f"❌ 테스트 실행 실패: {e}")
    
    print("\n" + "=" * 60)
    
    # 2단계: 첫 번째 실패 테스트 상세 분석
    print("2단계: 첫 번째 실패 테스트 상세 분석")
    print("-" * 40)
    
    try:
        # pytest -x로 첫 번째 실패에서 멈춤, 상세 정보 출력
        result = subprocess.run([
            sys.executable, "-m", "pytest", 
            "-x",               # 첫 번째 실패에서 멈춤
            "--tb=short",       # 짧은 traceback
            "--no-header",      # 헤더 제거
            "-v"                # verbose
        ], cwd=project_root, capture_output=True, text=True, timeout=120)
        
        print("첫 번째 실패 테스트 상세 정보:")
        print("STDOUT:")
        print(result.stdout)
        print("\nSTDERR:")
        print(result.stderr)
        print(f"\nReturn Code: {result.returncode}")
        
        # 분석 결과
        if result.returncode == 0:
            print("\n✅ 모든 테스트 통과!")
        else:
            print(f"\n❌ 테스트 실패 (Return Code: {result.returncode})")
            
    except subprocess.TimeoutExpired:
        print("⚠️ 상세 테스트 실행이 120초 시간 초과됨")
    except Exception as e:
        print(f"❌ 상세 테스트 실행 실패: {e}")
    
    print("\n" + "=" * 60)
    print("Hard Think 분석:")
    print("- 실패 원인을 표면적으로 보지 말고 근본 원인 분석")  
    print("- Import 오류인지, 모델 불일치인지, Mock 설정 문제인지 깊이 분석")
    print("- 공통 실패 패턴이 있는지 확인하여 체계적 해결")
    print("=" * 60)


if __name__ == "__main__":
    run_first_failed_test()