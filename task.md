绝对可以在本地用 Python 跑通这条链路。先直接回答你的 3 个问题，然后给一套最小可跑的命令/代码示例（面向 TikTok）。

⸻

问题解答
	1.	yt-dlp 获取的“音频流”是个 URL 吗？
是的。用 -g/--get-url（或 Python API 的 ydl.extract_info(..., download=False)）可以拿到临时直链 URL（通常几分钟内有效），比如 m4a/opus。你也可以选择直接下载到本地（不走 URL）。
	2.	AssemblyAI 的 STT 必须上传音频吗？
不必须。AssemblyAI 接受两种方式：

	•	audio_url：给一个公网可访问的音频 URL，它会自己拉取；
	•	上传本地文件：走它的 upload 端点（分片/流式），再用返回的 upload_url 去创建转录任务。
本地开发时，如果你已经有 yt-dlp 给的音频直链，直接填给 audio_url 最省事；如果直链容易过期或你想固化输入，就先下载后上传。

	3.	如果视频“有字幕”，yt-dlp 能直接提取吗？（TikTok）
可以，但取决于平台是否提供可抓的字幕轨。

	•	对 TikTok：很多视频带“自动字幕/贴片文字”，其中一部分会以字幕轨暴露出来，yt-dlp 能抓；另一部分只是烧录在画面里或以富文本呈现，没有可下载的字幕文件。
	•	你可以先用 --list-subs 看有没有可用轨；若有，--write-subs --sub-langs zh,* --convert-subs srt --skip-download 就能直接拿到 .srt/.vtt。
	•	若 没有字幕轨，就走你的 fallback：提取音频 → AssemblyAI STT。

⸻

最小命令速查（先跑通再上代码）

1) 仅列出可用字幕（TikTok 链接）

yt-dlp --list-subs "<tiktok_video_url>"

2) 直接下载字幕（若存在），不下载视频

yt-dlp --skip-download --write-subs --sub-langs "zh.*,en.*" \
       --convert-subs srt -o "%(id)s.%(ext)s" "<tiktok_video_url>"
# 成功的话，会得到 %(id)s.zh.srt / %(id)s.en.srt 等

3) 只取“音频直链 URL”（不下载）

yt-dlp -f bestaudio --get-url "<tiktok_video_url>"
# 输出一行临时的音频直链（尽快用）

4) 直接把音频下载到本地（可选）

yt-dlp -f bestaudio -o "%(id)s.%(ext)s" "<tiktok_video_url>"


⸻

Python 版最小骨架（字幕优先 → 没有就 STT）

依赖：pip install yt-dlp requests

import json, subprocess, tempfile, os, requests

ASSEMBLYAI_API_KEY = os.environ.get("ASSEMBLYAI_API_KEY")

def list_subs(url: str) -> str:
    # 返回 yt-dlp --list-subs 的纯文本结果
    out = subprocess.check_output(["yt-dlp", "--list-subs", url], text=True)
    return out

def download_subs(url: str, langs="zh.*,en.*") -> list[str]:
    # 若有字幕则下载为 .srt，返回文件路径列表
    cmd = [
        "yt-dlp", "--skip-download", "--write-subs",
        "--sub-langs", langs, "--convert-subs", "srt",
        "-o", "%(id)s.%(ext)s", url
    ]
    try:
        subprocess.check_call(cmd)
    except subprocess.CalledProcessError:
        return []
    # 简单扫当前目录的 .srt（你也可用更稳的输出模板）
    return [f for f in os.listdir(".") if f.endswith(".srt")]

def get_audio_url(url: str) -> str:
    # 拿到临时直链，尽快使用
    out = subprocess.check_output(["yt-dlp", "-f", "bestaudio", "--get-url", url], text=True)
    return out.strip().splitlines()[-1]

def aai_transcribe_audio_url(audio_url: str, language_code: str | None = None) -> dict:
    # 用 audio_url 方式让 AAI 自行拉取
    payload = {"audio_url": audio_url}
    if language_code:
        payload["language_code"] = language_code
    r = requests.post(
        "https://api.assemblyai.com/v2/transcript",
        headers={"Authorization": ASSEMBLYAI_API_KEY, "Content-Type": "application/json"},
        data=json.dumps(payload),
        timeout=30
    )
    r.raise_for_status()
    job = r.json()
    # 简单轮询（本地 Demo 用；生产请改 webhook）
    import time
    while True:
        s = requests.get(
            f"https://api.assemblyai.com/v2/transcript/{job['id']}",
            headers={"Authorization": ASSEMBLYAI_API_KEY},
            timeout=15
        ).json()
        if s["status"] in ("completed", "error"):
            return s
        time.sleep(2)

def main(tiktok_url: str, prefer_langs="zh.*,en.*", language_code=None):
    # 1) 先看有没有字幕
    try:
        subs_listing = list_subs(tiktok_url)
        # 简单判断一下是否存在可用语言（你也可以更精细解析）
        has_subs = any(tag in subs_listing.lower() for tag in ["zh", "en"])
    except subprocess.CalledProcessError:
        has_subs = False

    if has_subs:
        files = download_subs(tiktok_url, langs=prefer_langs)
        if files:
            print("✅ 提取到字幕：", files)
            return

    # 2) 没有字幕就走 STT
    audio_url = get_audio_url(tiktok_url)   # 临时直链，尽快用
    print("ℹ️  获取到音频直链（请尽快使用）：", audio_url[:80], "...")
    result = aai_transcribe_audio_url(audio_url, language_code=language_code)
    if result["status"] == "completed":
        print("✅ STT 成功，文本预览：\n", result["text"][:400])
        # 想要 SRT：/subtitles?format=srt
        srt = requests.get(
            f"https://api.assemblyai.com/v2/transcript/{result['id']}/subtitles",
            params={"format": "srt"},
            headers={"Authorization": ASSEMBLYAI_API_KEY},
            timeout=30
        ).text
        with open("subtitles.srt", "w", encoding="utf-8") as f:
            f.write(srt)
        print("✅ 已保存 SRT -> subtitles.srt")
    else:
        print("❌ STT 失败：", result.get("error"))

if __name__ == "__main__":
    # 示例：python script.py https://www.tiktok.com/@user/video/xxxx
    test_url = input("输入 TikTok 链接: ").strip()
    main(test_url, prefer_langs="zh.*,en.*", language_code=None)  # language_code 可留空自动识别


⸻

小贴士（TikTok 特有坑位）
	•	区域/年龄/登录限制：受限视频可能需要带 cookies 才能拿直链或字幕：
yt-dlp --cookies cookies.txt <url>（Python 中用 --cookies 同理）。
	•	直链有效期：是临时签名 URL，拿到后尽快创建转录任务或下载。
	•	字幕并不总有：TikTok 很多“字幕”只是画面贴片；这类无法用 --write-subs 提取，只能 STT。
	•	速率控制：批量跑时对 TikTok/AAI 做并发/重试/退避，避免 429。

⸻

结论回顾
	•	(1) yt-dlp 的音频流可以拿到URL（临时直链），也可以选择直接下载。
	•	(2) AssemblyAI 支持 audio_url 拉取或上传文件两种方式，不一定非得上传。
	•	(3) 如果 TikTok 视频存在可抓的字幕轨，yt-dlp 能直接提取字幕；否则就按你规划的 fallback 用 STT。

