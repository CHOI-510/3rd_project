# Nav2 파라미터와 정비소 지도

`repair_bringup robot.launch.py`에서 `fake_nav:=false`를 선택하면
`ns` 아래에 Nav2와 MoveTo 서버가 실행된다. Nav2 bringup은 `/tf`와
`/tf_static`을 상대 이름으로 remap한다. Isaac은 같은 namespace에
`scan`, `odom`, `tf`, `tf_static`을 발행하고 `cmd_vel`(Twist)을
구독한다. `/clock`은 전역이다. 프레임 이름은 `map`, `odom`,
`base_link`, `laser`를 사용한다.

`../maps/shop.yaml`과 `shop.pgm`은 원본 `environment_setting.usd`의
정적 충돌체를 월드 XY에 투영한 5 cm 지도다. Isaac 월드가 바뀌면
지도와 AMCL 초기 자세를 함께 확인한다. 초기 자세는 통합 USD의
`/World/ChargingArea/Robot1`에서 시작하는 robot1의 월드 XY와 yaw를 사용한다.
`/World/Robot1ROS2`에 ROS2 그래프가 저장돼 있다.

원본과 새 장면에서 각각 다시 추출한 지도 YAML과 PGM은 바이트 단위로
일치했다. 도메인 138에서 Map Server의 지도 로딩(840 × 520)을 확인했다.
장면을 재생해 `tool_rack`, `lift_1_tray`, `charge_A`의 AMCL 좌표를
`locations.yaml`에 반영했다.

도메인 138에서 `ns:=robot1 fake_nav:=false fake_manip:=true`로 시작한다.
`/robot1/move_to`로 `tool_rack`, `lift_1_tray`, `charge_A`를 순서대로
검증하고 `/robot1/amcl_pose`로 위치 오차 5 cm, 자세 오차 3° 이내를 확인한다.
