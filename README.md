# Smart Solity Doorlock — Home Assistant 커스텀 통합

솔리티(SOLITY) 스마트 도어락을 **SmartThings 없이** 솔리티 클라우드 API 및 ESPHome 블루투스 프록시(Bluetooth Proxy)로 직접 연동하는 Home Assistant 커스텀 통합구성요소입니다.

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/default)
[![version](https://img.shields.io/badge/version-v1.7.1-blue.svg)](https://github.com/justicepng/Smart-Solity-Doorlock/releases)

---

## ✨ 주요 기능

- 🔓 **잠금 / 해제(열기)** — `lock` 엔티티 지원 (도어락 물리 특성에 맞춘 안정적인 잠김 상태 유지)
- 🚪 **문 덜 닫힘(Sub-Latch) & 데드볼트 미잠김 감지** — 모티스 내 물리 서브 랫치 핀 센서와 연동하여 문이 덜 닫혔거나 데드볼트가 걸렸을 때 미잠김 상태 감지 및 `is_unclosed` 속성 제공
- 🚪 **현관문 열림 감지 바이너리 센서** — 모티스 서브 랫치와 연동되어 현관문 짝의 물리적 열림/닫힘 상태를 감지하는 독립 바이너리 센서 제공 (`binary_sensor.<도어락이름>_door`)
- 📡 **블루투스 프록시(Bluetooth Proxy) 로컬 직결 제어** — ESPHome 블루투스 프록시를 통해 클라우드 경유 없이 0초대 초고속 로컬 제어 지원
- 🔀 **3가지 제어 모드 (하이브리드 / 블루투스 / 클라우드)** — 블루투스를 우선 시도한 후 실패 시 클라우드로 자동 폴백하는 안심 하이브리드 모드 지원
- 👤 **얼굴키(1~7번) 별명 실시간 자동 동기화** — 솔리티 공식 앱에서 수정한 얼굴인식 키 별명을 클라우드 API(`/api_v2/addrNickname`)를 통해 수동 입력 없이 100% 자동 동기화 (`solity.sync_face_nicknames` 서비스 제공)
- 🕒 **출입 센서 발생 시각 표기** — 마지막 출입 센서(`last_access`) 상태에 `(HH:MM)` 형태의 출입 시각 자동 표기
- 🚨 **장시간 문열림 및 안전 경보** — 도어락 부저가 울리며 발생하는 장시간 문열림(코드 7) 수신 시 가상 닫힘 방지 및 상태 유지
- 🔋 **배터리 잔량 모니터링** — 도어락 배터리 상태 표시 및 HA 재시작 시에도 직전 상태 복원 유지
- 🚪 **실내 개폐(안에서 열고 나감) 자동 판별** — 내부 레버/열림 버튼 동작 시 실내 개폐로 자동 감지 (`direction: inside`)
- 🕑 **초고속 이벤트 감지** — 도어락을 깨우지 않는 클라우드 로그 폴링으로 배터리 소모 없이 수초 내 출입 감지
- ⚙️ **간결한 옵션 UI** — 복잡한 수동 입력 없이 제어 모드, BLE MAC 주소, 폴링 주기만 깔끔하게 설정

---

## 💡 권장 사항: Home Assistant 전용 계정 사용

스마트폰에서 솔리티 공식 앱을 주로 사용하시는 경우, **Home Assistant용 계정을 별도로 추가 발급하여 연동하는 것을 강력히 권장**합니다.

> [!TIP]
> **왜 전용 계정이 필요한가요?**
> - 솔리티 공식 스마트폰 앱과 Home Assistant가 동일한 관리자 계정으로 동시 로그인할 경우, 세션 충돌로 인해 스마트폰 앱에서 예기치 않게 로그아웃되거나 공식 앱의 푸시 알림 수신이 불안정해질 수 있습니다.
> - 별도 계정을 만들어 기기를 공유하면 스마트폰 앱의 로그인 및 푸시 알림에 전혀 간섭 없이 24시간 안정적으로 Home Assistant와 연동됩니다.

### 📌 전용 계정 등록 절차 (약 2분 소요)
1. **서브 계정 회원가입**: 솔리티 스마트 도어락 앱 또는 웹에서 별도의 이메일 주소(예: HA 전용 구글 계정 등)로 새 계정을 생성합니다.
2. **도어락 멤버 초대 (공유)**:
   - 스마트폰 솔리티 앱(기존 메인 계정) 실행 ➔ 도어락 선택 ➔ **[설정]** ➔ **[멤버 관리]** ➔ **[멤버 초대]**
   - 1번에서 생성한 **서브 계정의 이메일 주소**를 입력하고 초대를 보냅니다.
3. **초대 수락**:
   - 서브 계정으로 로그인하여 초대를 수락합니다 (도어락 제어 및 상태 확인 권한 획득).
4. **Home Assistant 연동**:
   - Home Assistant의 통합구성요소 추가 시 이 **서브 계정(전용 이메일 및 비밀번호)**으로 로그인합니다.

---

## 📦 설치 방법

### HACS (커스텀 저장소)
1. Home Assistant 접속 ➔ **HACS** ➔ 우측 상단 점 3개(⋮) ➔ **Custom repositories(커스텀 저장소)** 선택
2. 저장소 URL에 아래 주소 입력, 카테고리 **Integration(통합구성요소)** 선택 후 추가:
   ```
   https://github.com/justicepng/Smart-Solity-Doorlock
   ```
3. HACS 목록에서 **"Smart Solity Doorlock"** 검색 ➔ **다운로드** ➔ **Home Assistant 다시 시작**

### 수동 설치
저장소의 `custom_components/solity/` 폴더를 Home Assistant의 `/config/custom_components/` 디렉토리에 복사한 후 Home Assistant를 다시 시작합니다.

---

## ⚙️ 설정 및 옵션

### 1. 기본 등록
Home Assistant **설정** ➔ **기기 및 서비스** ➔ **통합구성요소 추가** ➔ **"Smart Solity"** 검색 ➔ **솔리티 계정(이메일/비밀번호)** 입력.

### 2. 구성 옵션 ([구성 / 옵션])
| 설정 항목 | 설명 | 기본값 |
| :--- | :--- | :---: |
| **제어 모드 (`control_mode`)** | `hybrid`(블루투스 우선 + 클라우드 폴백) / `bluetooth`(로컬 직결) / `cloud`(클라우드 전용) | `hybrid` |
| **블루투스 MAC 주소 (`ble_mac`)** | 도어락 BLE MAC 주소 (클라우드에서 자동 수신되나 필요 시 직접 지정 가능) | 자동 수신값 |
| **이벤트 로그 조회 주기 (`log_seconds`)** | 출입 감지 주기 (클라우드 캐시 조회, 배터리 소모 없음) | 10초 (5~600초) |
| **상태/배터리 조회 주기 (`status_minutes`)** | 도어락 배터리 및 하드웨어 상태 동기화 주기 (게이트웨이 부하 방지를 위해 권장 360분) | 360분 (1~1440분) |
| **자동 잠김 반영 지연 (`auto_close_seconds`)** | 문열림 감지 후 잠김 상태 복귀 지연 시간 | 5초 (1~300초) |

---

## 📊 제공 엔티티 및 속성

| 엔티티 | 표시 이름 (기본값) | 설명 | 주요 속성 |
| :--- | :--- | :--- | :--- |
| `lock.<도어락이름>` | `우리집 도어락` | 도어락 데드볼트 잠금/해제 및 상태 | `sub_latch`, `system_mode`, `is_unclosed`, `control_mode`, `ble_mac`, `ble_available`, `last_command`, `last_command_seconds`, `last_command_via`, `last_access_who`, `last_access_method`, `last_access_time` |
| `sensor.<도어락이름>_battery` | `배터리` | 배터리 잔량 (%) | `battery`, `device_class: battery` |
| `sensor.<도어락이름>_last_access` | `마지막 출입 기록` | 대시보드 표시용 최근 출입 기록 (누가 / 어떻게 / 시각) | `who`, `method`, `method_code`, `direction` (`inside`/`outside`), `datetime` |
| `sensor.<도어락이름>_last_access_time` | `마지막 출입 시각` | 최근 문 열림 발생 시각 (Timestamp, 상대 시간 표시) | `who`, `method`, `direction`, `datetime` |
| `sensor.<도어락이름>_today_access` | `오늘 출입` | 오늘 문을 연 총 횟수 (`건`) 및 자정 초기화 출입 목록 | `date`, `entries`, `who`, `method`, `datetime` |
| `sensor.<도어락이름>_rssi` | `신호 세기` | 블루투스 프록시에서 수신한 도어락 BLE 신호 세기 (`dBm`, 진단) | `device_class: signal_strength` |
| `sensor.<도어락이름>_count_card` / `count_password` / `count_fingerprint` | `등록 카드/비밀번호/지문 수` | 도어락에 등록된 인증 수단 개수 (진단) | `state_class: measurement` |
| `sensor.<도어락이름>_system_mode` / `sub_latch` | `시스템 모드` / `보조 래치` | 도어락 내부 시스템 모드 및 서브 랫치 상태 (진단) | `entity_category: diagnostic` |
| `event.<도어락이름>_door_event` | `출입 알림 이벤트` | 실시간 출입 이벤트 발생기 (`open`/`close`) (알림/자동화 전용) | `event_type`, `who`, `method`, `direction`, `log_code`, `synthetic` |
| `binary_sensor.<도어락이름>_door` | `현관문 열림 감지` | 물리적 현관문짝 접점 센서 (모티스 subLatch 연동: 문틀 닫힘/열림) | `confirmed`, `device_class: door` |
| `binary_sensor.<도어락이름>_gateway` | `게이트웨이 연결` | GW-100 Wi-Fi 게이트웨이 온라인 여부 (진단) | `gateway_conn_status`, `device_class: connectivity` |

### 💡 도어락 관련 센서 3종의 역할 구분
1. **`sensor.last_access` (마지막 출입 기록)**: 대시보드 카드에 "현재 가장 마지막에 출입한 사람"을 고정 텍스트로 표시하는 상태형 센서입니다. (동일 인물이 연속 출입하더라도 텍스트 상태를 유지)
2. **`event.door_event` (출입 알림 이벤트)**: 문이 열릴 때마다 고유한 타임스탬프의 펄스 이벤트를 발생시켜, 동일 인물이 1분 간격으로 연속 출입하더라도 텔레그램 알림이나 자동화가 100% 누락 없이 실행되도록 하는 이벤트 엔티티입니다.
3. **`binary_sensor.door` (현관문 열림 감지)**: 잠금장치(데드볼트)와 별개로, 모티스의 서브 랫치(`subLatch`) 물리 접점을 통해 현관문 짝이 실제로 문틀에 닫혀있는지(`off`), 열려있는지(`on`)를 감지하는 바이너리 센서입니다.

### 🔍 주요 진단 속성 설명
- `sub_latch`: 모티스 서브 랫치 핀 센서 상태 (`1`: 문 닫힘, `0`: 문 덜 닫힘/열림)
- `system_mode`: 데드볼트 모터 상태 (`1`: 정상 잠김, `0`: 미잠김)
- `is_unclosed`: 문이 덜 닫혔거나 데드볼트가 걸렸는지 여부 (`true` / `false`)
- `live_state`: 실시간 개폐 이벤트 활성 여부

---

## 🛠️ 추천 자동화 예시

### 1. 문 덜 닫힘 / 미잠김 경보 (텔레그램)
문이 열린 뒤 25초 이내에 정상적으로 닫히거나 잠기지 않았을 때 경고를 발송합니다.
```yaml
alias: "현관 도어락 미잠김 경보 (텔레그램)"
description: "현관문이 열린 후 25초 내에 정상 잠기지 않거나 장시간 문열림 발생 시 텔레그램 경고 알림 전송"
mode: restart
trigger:
  - trigger: state
    entity_id: event.hyeongwan_urijib_doeorag_door_event
    id: door_event
action:
  - choose:
      # Case 1: 도어락 자체 장시간 문열림 경보 (log_code == 7)
      - conditions:
          - condition: template
            value_template: "{{ trigger.to_state.attributes.log_code in ['7', 7] }}"
        sequence:
          - action: telegram_bot.send_message
            data:
              message: |
                ⚠️ [현관 도어락 경고]
                도어락에서 장시간 문열림 경보가 발생했습니다!
                현관문이 완전히 닫혔는지 확인해 주세요.
      # Case 2: 문열림 후 25초 경과 시 잠김 검증
      - conditions:
          - condition: template
            value_template: "{{ trigger.to_state.attributes.event_type == 'open' and not trigger.to_state.attributes.synthetic | default(false) and trigger.to_state.attributes.log_code not in ['7', 7] }}"
        sequence:
          - delay: "00:00:25"
          - action: homeassistant.update_entity
            target:
              entity_id: lock.hyeongwan_urijib_doeorag
          - delay: "00:00:03"
          - if:
              - condition: template
                value_template: "{{ state_attr('lock.hyeongwan_urijib_doeorag', 'sub_latch') in [0, '0'] or state_attr('lock.hyeongwan_urijib_doeorag', 'system_mode') in [0, '0'] or is_state('lock.hyeongwan_urijib_doeorag', 'unlocked') }}"
            then:
              - action: telegram_bot.send_message
                data:
                  message: |
                    ⚠️ [현관 도어락 경고]
                    현관문이 아직 정상적으로 잠기지 않았습니다!
                    문이 덜 닫혔거나 걸려있는지 확인해 주세요.
```

---

## ⚠️ 유의사항

- **원격 열기/제어 (클라우드)**: 클라우드를 통한 원격 제어는 도어락과 Wi-Fi 사이에 **스마트솔리티 Wi-Fi 게이트웨이(GW-100 등)**가 연동되어 있어야 동작합니다.
- **로컬 블루투스 직결 제어**: 집안에 ESPHome 블루투스 프록시가 설치되어 있고 도어락과 BLE 통신 범위(수 미터 이내)에 위치해야 합니다.
- **비밀번호 보안**: 계정 비밀번호는 원문 대신 솔리티 앱과 동일한 SHA-256 해시 형태로만 안전하게 보관됩니다.

---

## 📋 릴리스 변경 이력 (Changelog)

### v1.7.1 (2026-12-22)
- **제어 명령 지연/경로 진단 속성 추가**: `lock` 엔티티에 `last_command`(`lock`/`unlock`), `last_command_seconds`(소요 시간), `last_command_via`(`ble`/`cloud`) 속성을 기록하여 실제 응답 지연과 제어 경로를 즉시 확인 가능.
- **통합 `재구성(Reconfigure)` 지원**: HA [기기 및 서비스 → ⋮ → 재구성]에서 기존 엔티티 ID와 자동화를 유지한 채 솔리티 계정(이메일/비밀번호)을 안전하게 교체 가능 (`HA 2026.12` 호환).
- **배터리 전압 강하 보정 코디네이터 일원화 & 디버그 로그**: `coordinator.py` 레벨에서 모터 구동 후 15초간 일시적 배터리 하락을 통합 보정하고, `api.py`에 제어 명령(`open`/`close`) 응답 디버그 로그 추가.
- **GitHub Actions 자동 릴리스 워크플로우 추가**: `manifest.json` 버전 변경 시 자동으로 태그 및 GitHub Release가 생성되어 HACS 업데이트 누락 방지.

### v1.7.0 (2026-12-22)
- **상태 확인용 신규 센서 및 진단 엔티티 대폭 보강** (`Smart-Solity-Doorlock-BLE` 참고, 추가 폴링 없이 기존 수신 데이터 재활용):
  - **오늘 출입 (`today_access`)**: 오늘 문을 연 횟수(`건`)와 `entries` 목록(최신순 정렬, 자정 자동 초기화, HA 재시작 시 `RestoreSensor` 복구) 제공.
  - **마지막 출입 시각 (`last_access_time`)**: `Timestamp` 센서로 대시보드에서 `"3분 전"` 등 상대 시간 직관적 표시.
  - **신호 세기 (`rssi`)**: HA 블루투스 프록시가 수신한 도어락 BLE 신호 세기(`dBm`, 진단) 표시.
  - **게이트웨이 연결 (`gateway`)**: GW-100 Wi-Fi 게이트웨이 온라인 상태(`binary_sensor`, 진단) 표시.
  - **도어락 내부 상태 진단 센서 5종**: 기존 `lock` 속성에만 있던 등록 카드 수(`count_card`), 등록 비밀번호 수(`count_password`), 등록 지문 수(`count_fingerprint`), 시스템 모드(`system_mode`), 보조 래치(`sub_latch`)를 전용 진단 센서로 분리.
- **배터리 전압 강하 보정 (Motor Sag Compensation)**:
  - 잠금/해제 모터 구동 직후 12초 이내에 일시적으로 낮게 측정되는 배터리 수치를 무시하고 직전 안정 값을 유지하도록 개선.

### v1.6.7 (2026-10-21)
- **Wi-Fi 게이트웨이(GW-100) 과부하 프리징 및 먹통 현상 원천 차단**:
  - **문 열림 후 40회 연속 강제 상태 폴링 폭격 제거**: 기존에 문 열림 감지 시 작동하던 `_async_verify()`가 40초 동안 게이트웨이에 최대 40회의 물리적 RF 하드웨어 조회(`get_status`) 명령을 난사하여 저사양 IoT 게이트웨이(GW-100)의 버퍼 오버플로우 및 MQTT 소켓 다운(`gatewayConnStatus: N`)을 유발하던 문제를 원천 해결.
  - **도어락 하드웨어 특성에 맞춘 비간섭 모니터링**: 솔리티 도어락은 문이 닫히면 5초 내 자체 물리 모터로 자동 잠김(Auto-Lock)되므로, 불필요한 게이트웨이 하드웨어 호출을 중단하고 Home Assistant 내부 타이머 및 패시브 클라우드 메타데이터(`GET /api_v2/myDevice`)를 활용하여 게이트웨이 부하 0% 달성.
  - **무한 재시도 루프(`_async_recover`) 제거**: 게이트웨이나 도어락 응답 지연 시 백그라운드에서 끝없이 재시도하던 루프를 제거하여 게이트웨이 24시간 연결 안정성 확보.
  - **수동 제어 검증 최적화**: HA UI에서 수동으로 문열림/잠금을 눌렀을 때만 모터 동작 시간(3초) 대기 후 단 1회 가볍게 상태를 확인하도록 경량화.

### v1.6.6 (2026-10-21)
- **Wi-Fi 게이트웨이 오프라인 시 블루투스 즉시 폴백 및 알림 누락 완전 해결**:
  - **게이트웨이 오프라인 실시간 감지**: 게이트웨이가 오프라인(`gatewayConnStatus: N`)인 경우 클라우드 로그를 무작정 기다리지 않고 감지 즉시 **2초 만에 초고속 로컬 BLE 알림** 발송.
  - **오프라인 다중 출입 알림 누락 버그 수정**: 이전 1회 폴백 후 불리언 플래그가 클라우드 로그 도착 전까지 리셋되지 않아 이후 모든 출입 알림이 누락되던 치명적 버그 해결 (고유 이벤트 타임스탬프 기반 관리로 전환하여 게이트웨이가 끊겨도 매 출입마다 알림 발송).
  - **BLE 패킷 필터링 강화**: HA Bluetooth 콜백 매처에 `connectable: False` 및 `ACTIVE` 스캐닝을 지정하여 비연결성 브로드캐스트 비콘 및 스캔 응답 패킷까지 100% 수신.
  - **출입 쿨다운 최적화**: 연속적인 가족 출입 누락을 방지하기 위해 쿨다운을 35초로 최적화(자동잠금 패킷은 차단하면서 연속 출입 허용).

### v1.6.5 (2026-10-17)
- **문닫힘/자동잠금(Auto-Lock) 무선 신호에 의한 중복 알림 원천 차단**:
  - 도어락 해제 후 사람이 진입하여 문이 닫히고 데드볼트가 자동으로 잠길 때 발생하는 2차 BLE 신호(약 15~40초 후)로 인해 가짜 문열림 폴백 타이머가 새로 시작되던 버그 완벽 해결.
  - 도어락 출입 전체 사이클(열림-통과-닫힘-자동잠금)을 충분히 커버하도록 **BLE 감지 쿨다운을 90초로 연장**.
  - **양방향 클라우드 이벤트 억제 윈도우(90초)** 도입: 클라우드 원본 로그(얼굴인식, 실내개폐 등)가 수신되면 이후 90초 동안의 잔여 BLE 패킷 및 대기 중인 폴백 타이머를 완전히 무효화.
  - 클라우드 대기 기본 시간을 **60초**로 확대하고 세분화된 단계적 폴링(3s, 7s, 12s, 17s, 22s, 28s, 35s, 42s, 50s, 58s) 적용.
  - 하나의 출입 이벤트당 **단 1회의 정확한 서버 기록 알림**만 발송되도록 보장.

### v1.6.4 (2026-10-16)
- **클라우드 상세 로그 대기 시간 최대 45초로 연장 & 사용자 옵션화**:
  - 게이트웨이 및 클라우드 업로드 지연(통상 15~25초)을 충분히 수용하도록 BLE 감지 후 기본 대기 시간을 **45초**로 대폭 확대.
  - 조밀한 주기적 재조회(3s, 7s, 12s, 17s, 22s, 28s, 35s, 42s)를 수행하여 클라우드에 로그가 도착하는 순간 즉시 감지하여 알림 발송.
  - 사용자가 네트워크 환경에 맞게 HA [구성] 화면에서 대기 시간(15초~180초)을 직접 설정 가능.
  - '블루투스 감지' 알림의 성급한 발송을 방지하고, 100% 서버 원본 기록(얼굴인식, 실내개폐, 비밀번호 등)으로 안정적 알림 제공.

### v1.6.3 (2026-10-16)
- **통합구성요소 [구성] UI에서 얼굴 1~10번 사용자 이름 직접 관리 지원**:
  - 도어락에 새로운 얼굴이 등록되거나 변경되었을 때, **소스코드 수정이나 재부팅 없이** Home Assistant의 **[설정 > 기기 및 서비스 > Smart Solity > 구성]** 화면에서 슬롯 번호별로 사용자 이름을 직접 등록/수정 가능.
- **새로운 얼굴키 출입 시 Home Assistant 자동 영구 알림(Persistent Notification) 제공**:
  - 아직 이름이 등록되지 않은 새로운 슬롯 번호로 출입 시, HA 상단 알림창에 "새로운 얼굴키(N번) 출입 감지됨" 알림을 자동으로 띄워 손쉽게 설정으로 유도.
- **기본 얼굴 매핑 테이블 정돈**:
  - 미사용/가상 슬롯(7, 8, 10번 등)에 대한 임의 매핑을 제거하여, 새로 추가된 얼굴이 엉뚱한 가족 이름으로 잘못 표시되는 현상 원천 방지.

### v1.6.2 (2026-10-16)
- **클라우드 얼굴인식/출입 상세 로그 대기 시간 대폭 연장 (25초)**: 블루투스 신호 감지 후 게이트웨이가 클라우드로 로그를 업로드할 때까지 충분한 시간(25초) 동안 단계적 재조회(4s, 10s, 18s)를 수행하여, 성급한 '블루투스 감지' 알림 대신 진짜 얼굴인식 알림이 먼저 나가도록 개선.
- **BLE 폴백 시 기준 시간 오염 방지 버그 수정**: 임시 블루투스 이벤트 발생 시 내부 기준 시간(`_last_dt`)이 앞당겨져 뒤이어 도착한 클라우드의 실제 얼굴인식 로그가 버려지던 문제 해결.
- **클라우드 실시간 동기화 복구**: 클라우드 로그 수신 시 진행 중이던 블루투스 폴백 타이머 및 재시도 즉시 취소.

### v1.6.1 (2026-10-16)
- **BLE 폴백 타이밍 최적화 (10초)**: 로컬 BLE 감지 후 클라우드 상세 로그 대기 시간을 3.5초에서 10.0초로 연장하여 스마트브릿지 게이트웨이의 클라우드 동기화 시간 확보.
- **클라우드 상세 로그 우선 복구**: BLE 감지 이전 시점보다 최신 클라우드 로그가 도착하면 임시 블루투스 로그를 즉시 폐기하고 상세 로그(얼굴인식 등)로 대체.
- **엔티티 기본 표시 이름 직관적 개선**:
  - `마지막 출입` ➔ `마지막 출입 기록` (대시보드 표시용)
  - `도어 이벤트` ➔ `출입 알림 이벤트` (텔레그램 자동화용)
  - `문` ➔ `현관문 열림 감지` (물리 현관문짝 접점 센서)

### v1.6.0 (2026-10-14)
- **현관문 접점 바이너리 센서(`binary_sensor.<도어락이름>_door`) 추가**: 모티스 서브 랫치(`subLatch`) 기반 물리 문열림 감지.
- **초고속 상태 검증 버스트(`_async_verify`)**: 문열림 후 불필요한 15초 HTTP 대기를 제거하고 문 상태에 따른 적응형 재확인.
- **도어락 복구 워커(`_async_recover`)**: 게이트웨이 일시 응답 지연 시 엔티티 불가(Unavailable) 플래핑 방지 및 단계적 백오프 재시도.

---

## 📄 라이선스 및 면책

본 통합구성요소는 비공식 커스텀 프로젝트이며 솔리티(SOLITY) 공식 제조사와는 무관합니다. 개인 스마트홈 환경에서 본인 소유의 계정 및 도어락에 한해 사용하시기 바랍니다.
