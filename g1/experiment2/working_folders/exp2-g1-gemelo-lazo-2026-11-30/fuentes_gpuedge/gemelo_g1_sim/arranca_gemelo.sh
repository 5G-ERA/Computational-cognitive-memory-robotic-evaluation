#!/bin/bash
# Arranque idempotente del gemelo G1 en gpuedge (imagen ORIGINAL preservada, nunca rebuild).
set -e
cd /home/ros
if ! docker image inspect g1sim:humble >/dev/null 2>&1; then
  echo "== cargando imagen preservada (tarda unos minutos)..."
  docker load < g1sim_humble_ORIGINAL.tar.gz
fi
docker image inspect g1sim:humble --format "imagen: {{.Id}}" | head -1
if ! docker ps -a --format "{{.Names}}" | grep -q "^g1sim$"; then
  echo "== creando contenedor..."
  docker run -d --name g1sim \
    --security-opt seccomp=unconfined \
    -p 6080:80 -p 5900:5900 -p 8765:8765 \
    -e LIBGL_ALWAYS_SOFTWARE=1 \
    -v /home/ros/g1_sim_docker/g1_ws:/home/ubuntu/g1_ws \
    --shm-size 1g --restart unless-stopped \
    g1sim:humble
else
  docker start g1sim >/dev/null
fi
sleep 8
echo "== lanzando simulacion (headless)..."
docker exec -d g1sim bash -c "source /opt/ros/humble/setup.bash && source /home/ubuntu/g1_ws/install/setup.bash && ros2 launch g1_sim lab.launch.py gui:=false > /tmp/lab_launch.log 2>&1"
for i in $(seq 1 30); do
  n=$(docker exec g1sim grep -c "Successfully spawned" /tmp/lab_launch.log 2>/dev/null || echo 0)
  [ "$n" -ge 1 ] && break
  sleep 2
done
echo "spawned: $n"
echo "== rosbridge (instalado a MANO en el contenedor: NO va en la imagen, hallazgo auditoria 7-ago)..."
docker exec g1sim bash -c "source /opt/ros/humble/setup.bash && ros2 pkg prefix rosbridge_server >/dev/null 2>&1" ||   docker exec g1sim bash -c "sudo apt-get update -qq && sudo apt-get install -y -qq ros-humble-rosbridge-suite"
echo "== lanzando rosbridge..."
docker exec -d g1sim bash -c "source /opt/ros/humble/setup.bash && source /home/ubuntu/g1_ws/install/setup.bash && ros2 launch rosbridge_server rosbridge_websocket_launch.xml port:=8765"
sleep 5
docker exec g1sim bash -c "ss -tln | grep 9090 || ss -tln | grep 8765" || true
echo "== listo"
