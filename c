#!/usr/bin/env bash
. /etc/os-release
echo "os      $PRETTY_NAME $(uname -m)"
echo "cpu     $(nproc) vcpu"
free -m | awk '/Mem:/{printf "ram     total %.1fG  used %.1fG  available %.1fG\n",$2/1024,$3/1024,$7/1024}'
df -h / | awk 'NR==2{print "disk    size "$2"  used "$3"  free "$4}'
echo "docker  $(docker --version 2>/dev/null | cut -d, -f1)  compose $(docker compose version --short 2>/dev/null)"
echo "top memory:"
ps -eo rss,comm --sort=-rss | awk 'NR>1&&NR<=8{printf "        %5.0fM  %s\n",$1/1024,$2}'
for h in acrlcpub.azurecr.io/v2/ agent-gateway.livekit.cloud registry-1.docker.io/v2/ github.com; do
  code=$(curl -s -o /dev/null -m 8 -w '%{http_code}' "https://$h")
  [ "$code" = "000" ] && code="BLOCKED"
  printf "net     %-30s %s\n" "$h" "$code"
done
echo "ports   $(ss -tuln | awk 'NR>1{n=split($5,a,":");print $1"/"a[n]}' | sort -u | tr '\n' ' ')"
echo "containers (sudo password may be asked):"
sudo docker ps --format '        {{.Names}}  {{.Image}}  {{.Status}}' 2>&1 | head -8
echo "ufw     $(sudo ufw status 2>/dev/null | head -1)"
echo "done"
