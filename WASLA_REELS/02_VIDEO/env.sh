# source env.sh <film 1..5>
D_="$(cd "$(dirname "${BASH_SOURCE[0]}")"; pwd)"; export W=1080 H=1920 PAGE=/short/f$1/film.html SHORT=$D_ NODE_PATH=$(npm root -g) NPM=$(npm root -g) FR=/tmp ENGINE=$(cd "$D_/../../SHOP_CHALLENGE_YOUTUBE/05_VIDEO_EDITING"; pwd)
