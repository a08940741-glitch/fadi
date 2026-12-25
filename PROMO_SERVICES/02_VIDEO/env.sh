# common settings: source env.sh   (FR = folder with the recordings as pictures, NPM = node_modules with three)
export W=1080 H=1920 PAGE=/short/promo.html SHORT="$(cd "$(dirname "${BASH_SOURCE[0]}")"; pwd)" NODE_PATH=$(npm root -g) ENGINE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../SHOP_CHALLENGE_YOUTUBE/05_VIDEO_EDITING"; pwd)"
