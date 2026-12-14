### Lab 20 - complete lab bring-up - 2026-12-12T17:24:46+05:30

## 1. docker compose ps
NAME        IMAGE                   COMMAND                  SERVICE     CREATED          STATUS                        PORTS
frigate     frigate:latest          "/init"                  frigate     12 minutes ago   Up About a minute (healthy)   0.0.0.0:5000->5000/tcp, [::]:5000->5000/tcp, 0.0.0.0:8554-8555->8554-8555/tcp, [::]:8554-8555->8554-8555/tcp, 0.0.0.0:8971->8971/tcp, [::]:8971->8971/tcp, 0.0.0.0:8555->8555/udp, [::]:8555->8555/udp
mosquitto   eclipse-mosquitto:2.0   "/docker-entrypoint.…"   mosquitto   12 minutes ago   Up 12 minutes                 0.0.0.0:1883->1883/tcp, [::]:1883->1883/tcp

## 2. compose file
# VisionGuard lab stack - official Frigate bring-up shape (handbook Lab 20).
services:
  mosquitto:
    container_name: mosquitto
    image: eclipse-mosquitto:2.0
    command: mosquitto -c /mosquitto-no-auth.conf # lab broker, no auth
    restart: unless-stopped
    ports:
      - "1883:1883"

  frigate:
    container_name: frigate
    image: frigate:latest
    restart: unless-stopped
    shm_size: "512mb" # docs rule: ~210MB per 2 cams at 720p
    volumes:
      - ./docker-config:/config
      - ./docker-media:/media/frigate
      - /etc/localtime:/etc/localtime:ro
      - type: tmpfs
        target: /tmp/cache
        tmpfs:
          size: 1000000000
    ports:
      - "8971:8971" # authenticated UI/API (TLS)
      - "5000:5000" # internal, unauthenticated - lab only
      - "8554:8554" # RTSP restream
      - "8555:8555/tcp" # WebRTC tcp
      - "8555:8555/udp" # WebRTC udp
    environment:
      FRIGATE_RTSP_PASSWORD: "labpassword"
    security_opt:
      - no-new-privileges:true
    # cap_drop: [ALL] is in the handbook, but this image's s6 init needs chown on
    # /dev/shm logs and /tmp/cache, so ALL cannot be dropped here. See SETUP.md.
    extra_hosts:
      - "host.docker.internal:host-gateway"
    depends_on:
      - mosquitto

## 3. first startup lines (containers)
s6-rc: info: service s6rc-oneshot-runner successfully started
s6-rc: info: service s6rc-fdholder successfully started
s6-rc: info: service fix-attrs successfully started
s6-rc: info: service legacy-cont-init successfully started
s6-rc: info: service log-prepare successfully started
s6-rc: info: service go2rtc-log: starting
s6-rc: info: service go2rtc-log successfully started
s6-rc: info: service nginx-log successfully started
s6-rc: info: service frigate-log successfully started
s6-rc: info: service certsync-log successfully started
s6-rc: info: service init-usermod successfully started
s6-rc: info: service init-devices successfully started
s6-rc: info: service prepare successfully started
s6-rc: info: service go2rtc: starting
s6-rc: info: service go2rtc successfully started
s6-rc: info: service go2rtc-healthcheck: starting
s6-rc: info: service go2rtc-healthcheck successfully started
s6-rc: info: service frigate successfully started
2026-12-12 17:12:26.621932197  [INFO] Preparing new go2rtc config...
2026-12-12 17:12:26.829401931  [INFO] Starting go2rtc...
2026-12-12 17:12:26.832939330  17:12:26.832 INF go2rtc platform=linux/amd64 revision=e220416 version=1.10.0
2026-12-12 17:12:26.832940855  17:12:26.832 INF config path=/config/go2rtc_homekit.yml
2026-12-12 17:12:30.178899002  [2026-12-12 17:12:30] frigate.util.config            INFO    : Checking if frigate config needs migration...
2026-12-12 17:12:30.221113088  Key     : cameras -> warehouse_cam -> ffmpeg -> inputs -> 1 -> roles -> 0
2026-12-12 17:12:30.221402297  [2026-12-12 17:12:30] frigate.util.config            INFO    : Finished frigate config migration...
--- 8971 / 5000 checks
8971 without cookie: 401
8971 with login cookie: 200
5000 internal api: 200
