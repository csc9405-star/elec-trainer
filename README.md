# 전기기사 실기 트레이너

전기기사 실기 기출 도면·이론·단답·오답을 한 페이지에서 공부하는 오프라인 학습 PWA입니다.

- 배포 주소: https://csc9405-star.github.io/elec-trainer/
- 탭: **이론**(2021 KEC 적용 기본이론, 쪽 이미지) · **기출**(단원별 기출문제, 도면 포함) · **단답**(변압기·보호계전기 등 분야별 단답) · **오답**
- 학습 기록은 브라우저 `localStorage`의 `ee-practical-v1` 키에만 저장됩니다(서버 전송 없음).
- 헤더의 **백업** 버튼으로 학습 기록 JSON을 내려받고, **복원** 버튼으로 백업 JSON을 골라 기록을 되돌립니다(복원 후 새로고침).
- 헤더의 **강의·쇼츠 ↗** 링크로 전기 실기 통합 노트(https://csc9405-star.github.io/elec-study/)에 바로 이동합니다.

## 구성

| 파일 | 역할 |
| --- | --- |
| `index.html` | 앱 본체(문제 데이터·화면·스크립트 포함) |
| `manifest.json` | PWA 매니페스트(이름·아이콘·standalone) |
| `sw.js` | 서비스 워커 — 앱 셸 프리캐시 + 이미지 런타임 캐시 |
| `icon-192.png` · `icon-512.png` · `apple-touch-icon.png` | 홈 화면 아이콘 |
| `ddp/*.webp` · `thp/*.webp` · `img/*.svg` | 단답·이론 쪽·기출 도면 이미지 |
| `make_icons.py` · `patch_pwa.py` | 아이콘 생성·PWA 패치 스크립트(빌드 보조) |
| `tests/` | 로컬 Playwright 검증 스크립트 |

## 아이폰 홈 화면에 추가

Safari에서 https://csc9405-star.github.io/elec-trainer/ 를 연 뒤 **공유 → 홈 화면에 추가**를 누르면 앱처럼 전체 화면으로 열립니다.
