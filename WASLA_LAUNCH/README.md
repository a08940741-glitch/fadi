# فيديو إطلاق منصة وصلة (1 يناير 2027)

فيديو عمودي 1080×1920، 33 ثانية. الملف النهائي: `03_FINAL/WASLA_LAUNCH_1_JANUARY.mp4` (ما كيترفعش لـ git)، ومعاه الغلاف `COVER.jpg` والترجمة `WASLA.srt` ونص المنشور `POST_TEXT.md`.

- `01_VOICE/`: النص (`voice.py`) والجمل mp3 والتوقيت ديال كل كلمة. الصوت: ‏ar-MA-JamalNeural ديال Microsoft Edge (صوت اصطناعي مغربي).
- `02_VIDEO/`: المشاهد (`wasla.js`)، التوقيت (`timeline.py`)، الموسيقى (`wasla_music.py`)، المزج (`mix.py`)، التجميع والفحص (`finish.sh`، `qc.py`). المحرك فـ `SHOP_CHALLENGE_YOUTUBE/05_VIDEO_EDITING`.
- صور الموقع حقيقية من waslacod.pages.dev. «يوسف» والإيميل ديالو مثال تكتب فالخانة فقط، وما تصيفطش. لوحة التحكم هي الصورة اللي فالموقع، ببيانات تجريبية.
- الخط IBM Plex Sans Arabic برخصة OFL. الموسيقى والمؤثرات مولدة بالكود.

إعادة الإخراج: `python timeline.py`، ومن بعد `source env.sh`، و`node still.mjs <dir> cues` و`render_parts.sh <seg> 0-1006` من مجلد المحرك، ومن بعد `mix.py` و`finish.sh`.
