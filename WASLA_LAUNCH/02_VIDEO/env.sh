# common settings: source env.sh   (NPM = node_modules, FR = any folder: this film uses no recordings)
export W=1080 H=1920 PAGE=/short/wasla.html SHORT="$(cd "$(dirname "${BASH_SOURCE[0]}")"; pwd)" NODE_PATH=$(npm root -g) NPM=$(npm root -g) FR=${FR:-/tmp} ENGINE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../SHOP_CHALLENGE_YOUTUBE/05_VIDEO_EDITING"; pwd)"
