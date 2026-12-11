# repair_web · 작업자 웹

은정 · PC B에서 정적 HTTP와 rosbridge를 실행한다. 같은 네트워크의 태블릿에서 `http://<PC B IP>:8080`에 접속한다. 브라우저는 WebSocket(기본 9090)으로 `/control/status`를 구독하고 관제 허용 서비스에 요청한다. launch가 공통 YAML로 `config.json`을 생성한다.

```bash
ros2 launch repair_bringup pc_b.launch.py gui:=false web:=true
ros2 launch repair_bringup fake_all.launch.py gui:=false web:=true
# 관제가 이미 실행 중일 때 웹만 실행
ros2 launch repair_web web.launch.py http_port:=8090 ws_port:=9091
```

ROS 없이 화면만 보려면 레포에서 `cd repair_web/web && python3 -m http.server 8080` 후 `http://localhost:8080/?demo=1`을 연다. demo의 조작은 표시만 하고, fake_all은 실제 관제 서비스를 호출한다. 완료 기준은 두 브라우저에서 상태 갱신과 요청·완료가 관제에 반영되는 것이다.
