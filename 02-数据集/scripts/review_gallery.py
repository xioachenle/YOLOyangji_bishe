# -*- coding: utf-8 -*-
"""
图片审核台生成器（本地网页，点选剔除，分页浏览）
================================================
用法：
  python review_gallery.py --dir D:/毕业设计/dataset/raw_download/healthy
  python review_gallery.py --dir D:/毕业设计/dataset/raw_download/sick --title "病鸡审核"

生成 review.html（放在该目录下），浏览器打开：
  - 点图片 = 标记剔除（红叉）；再点 = 取消
  - 每页 48 张，上一页/下一页（左右方向键也可翻页）
  - 顶部实时显示 总数 / 保留 / 剔除 / 页码
  - "导出剔除清单" -> 文本框，复制后存成 reject.txt
  - 标记存浏览器 localStorage，关掉重开还在

审核完执行：
  python apply_review.py --dir <同一目录> --list reject.txt

注：不用 loading="lazy" —— 在无头/离屏浏览器里懒加载不触发，图片会全白。
    改成固定每页 48 张，加载稳定且方便跟踪进度。
"""
import argparse, os, html

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
PAGE_SIZE = 48

TPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  body {{ font-family: "Microsoft YaHei", sans-serif; margin: 0; background: #1e1e1e; color: #ddd; }}
  header {{ position: sticky; top: 0; background: #252526; padding: 10px 16px; z-index: 10;
            border-bottom: 1px solid #3c3c3c; display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }}
  h1 {{ font-size: 15px; margin: 0; font-weight: 600; }}
  .stat {{ font-size: 13px; color: #9cdcfe; }}
  .stat b {{ color: #fff; }}
  button {{ background: #0e639c; color: #fff; border: 0; padding: 6px 12px; border-radius: 3px;
            cursor: pointer; font-size: 13px; }}
  button:hover {{ background: #1177bb; }}
  button:disabled {{ background: #444; color: #888; cursor: default; }}
  button.warn {{ background: #a1260d; }}
  #grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 8px; padding: 12px; }}
  .card {{ position: relative; background: #2d2d30; border-radius: 4px; overflow: hidden; cursor: pointer;
           border: 2px solid transparent; }}
  .card img {{ width: 100%; height: 150px; object-fit: cover; display: block; background: #111; }}
  .card .name {{ font-size: 11px; padding: 3px 5px; color: #aaa; white-space: nowrap; overflow: hidden;
                 text-overflow: ellipsis; }}
  .card.rej {{ border-color: #f14c4c; }}
  .card.rej::after {{ content: "✕ 剔除"; position: absolute; inset: 0; background: rgba(200,30,30,.55);
                      color: #fff; font-size: 22px; display: flex; align-items: center; justify-content: center; }}
  #panel {{ display: none; position: fixed; inset: 8% 8%; background: #1e1e1e; border: 1px solid #555;
            padding: 14px; z-index: 99; border-radius: 6px; }}
  #panel textarea {{ width: 100%; height: 70%; background: #111; color: #0f0; border: 1px solid #444;
                     font-family: Consolas, monospace; font-size: 12px; }}
</style>
</head>
<body>
<header>
  <h1>{title}</h1>
  <span class="stat">总数 <b id="t">0</b></span>
  <span class="stat">保留 <b id="k">0</b></span>
  <span class="stat" style="color:#f14c4c">剔除 <b id="r">0</b></span>
  <span class="stat">第 <b id="pg">1</b>/<b id="tp">1</b> 页</span>
  <button id="prev" onclick="go(-1)">上一页</button>
  <button id="next" onclick="go(1)">下一页</button>
  <button onclick="exportList()">导出剔除清单</button>
  <button class="warn" onclick="clearAll()">清空标记</button>
</header>
<div id="grid"></div>
<div id="panel">
  <div style="margin-bottom:8px">复制清单存成 reject.txt，再运行 apply_review.py：
    <button onclick="copyList()">复制</button>
    <button onclick="document.getElementById('panel').style.display='none'">关闭</button>
  </div>
  <textarea id="out" readonly></textarea>
</div>
<script>
const FILES = {files};
const PAGE_SIZE = {page_size};
const KEY = "review_" + {key};
let rejected = new Set(JSON.parse(localStorage.getItem(KEY) || "[]"));
let page = 0;
const pages = Math.max(1, Math.ceil(FILES.length / PAGE_SIZE));

function render() {{
  const g = document.getElementById("grid");
  g.innerHTML = "";
  FILES.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE).forEach(f => {{
    const d = document.createElement("div");
    d.className = "card" + (rejected.has(f) ? " rej" : "");
    d.innerHTML = '<img src="' + encodeURI(f) + '"><div class="name">' + f + '</div>';
    d.onclick = () => {{
      if (rejected.has(f)) rejected.delete(f); else rejected.add(f);
      localStorage.setItem(KEY, JSON.stringify([...rejected]));
      d.classList.toggle("rej");
      updateStats();
    }};
    g.appendChild(d);
  }});
  updateStats();
}}
function updateStats() {{
  document.getElementById("t").textContent = FILES.length;
  document.getElementById("r").textContent = rejected.size;
  document.getElementById("k").textContent = FILES.length - rejected.size;
  document.getElementById("pg").textContent = page + 1;
  document.getElementById("tp").textContent = pages;
  document.getElementById("prev").disabled = page <= 0;
  document.getElementById("next").disabled = page >= pages - 1;
}}
function go(d) {{
  page = Math.min(Math.max(page + d, 0), pages - 1);
  render();
  window.scrollTo(0, 0);
}}
function exportList() {{
  document.getElementById("out").value = [...rejected].join("\\n");
  document.getElementById("panel").style.display = "block";
}}
function copyList() {{
  const t = document.getElementById("out");
  t.select(); document.execCommand("copy"); alert("已复制 " + rejected.size + " 个文件名");
}}
function clearAll() {{
  if (!confirm("清空所有剔除标记？")) return;
  rejected.clear(); localStorage.removeItem(KEY); render();
}}
document.addEventListener("keydown", e => {{
  if (e.key === "ArrowRight") go(1);
  if (e.key === "ArrowLeft") go(-1);
}});
render();
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--title", default=None)
    ap.add_argument("--page-size", type=int, default=PAGE_SIZE)
    args = ap.parse_args()

    d = args.dir
    files = sorted(f for f in os.listdir(d) if os.path.splitext(f)[1].lower() in IMG_EXT)
    if not files:
        raise SystemExit(f"{d} 下没有图片")
    title = args.title or f"审核：{os.path.basename(d)}（{len(files)} 张）"
    key = str(abs(hash(os.path.abspath(d))) % 10**8)

    out = os.path.join(d, "review.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(TPL.format(title=html.escape(title),
                           files="[" + ",".join(f'"{html.escape(x)}"' for x in files) + "]",
                           page_size=args.page_size,
                           key=key))
    print(f"生成审核页: {out}")
    print(f"图片 {len(files)} 张，共 {max(1, -(-len(files) // args.page_size))} 页")


if __name__ == "__main__":
    main()
