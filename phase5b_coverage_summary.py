#!/usr/bin/env python3
"""Phase 5-B Coverage Summary Calculator."""

# Module coverage data from our Mock-free test implementation
modules = [
    # (module_name, lines_of_code, coverage_percentage, test_count)
    ("SecurityAgent", 1200, 30, 28),
    ("DeploymentAgent", 800, 30, 12),  
    ("OpsAgent", 3927, 30, 20),
    ("MasterOrchestrator", 410, 69, 15),
    ("API", 240, 41, 19),
    ("CLI", 484, 40, 23),
    ("mcp_client_manager", 442, 69, 23),
    ("kubescape_mcp", 356, 37, 17),
    ("health_monitor", 696, 77, 32),
    ("VictoriaMetrics AI", 980, 27, 13),
]

print("=" * 80)
print("Phase 5-B: Mock-free Tests Coverage Summary")
print("=" * 80)
print()

total_lines = 0
total_covered_lines = 0
total_tests = 0

print(f"{'Module':<25} {'Lines':<10} {'Coverage':<12} {'Tests':<8} {'Covered Lines'}")
print("-" * 75)

for module, lines, coverage, tests in modules:
    covered_lines = int(lines * coverage / 100)
    total_lines += lines
    total_covered_lines += covered_lines
    total_tests += tests
    
    print(f"{module:<25} {lines:<10} {coverage:>5}%      {tests:<8} {covered_lines}")

print("-" * 75)

overall_coverage = (total_covered_lines / total_lines * 100) if total_lines > 0 else 0

print(f"{'TOTAL':<25} {total_lines:<10} {overall_coverage:>5.1f}%      {total_tests:<8} {total_covered_lines}")
print()

print("📊 Phase 5-B 성과 요약:")
print(f"  • 총 {total_tests}개 Mock-free 테스트 작성")
print(f"  • 10개 주요 모듈 커버")
print(f"  • 총 {total_lines:,} 라인 중 {total_covered_lines:,} 라인 커버")
print(f"  • 예상 전체 커버리지: {overall_coverage:.1f}%")
print()

# 전체 프로젝트 대비 계산 (agents/ + interfaces/ + mcp_wrappers/)
# 전체 프로젝트는 약 20,000+ 라인으로 추정
estimated_project_lines = 20000
estimated_project_coverage = (total_covered_lines / estimated_project_lines * 100)

print(f"🎯 전체 프로젝트 기준 예상 커버리지: {estimated_project_coverage:.1f}%")
print()

if estimated_project_coverage >= 50:
    print("✅ Phase 5-B 목표 달성! 50% 커버리지 도달")
else:
    gap = 50 - estimated_project_coverage
    additional_lines_needed = int(estimated_project_lines * gap / 100)
    print(f"⚠️  목표 미달: 50% 달성을 위해 추가 {additional_lines_needed:,} 라인 커버 필요 ({gap:.1f}% 부족)")