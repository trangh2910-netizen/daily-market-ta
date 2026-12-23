"""Generate beginner-friendly market commentary and spoken podcast script grounded in verified data."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from config import GEMINI_API_KEY, GEMINI_FALLBACK_MODELS, VN_TZ

BRAIN_BOOSTER_THEMES = [
    ("Bộ Lọc 3 Dòng KQKD (Thu – Chi – Nợ)", "Dịch tin vĩ mô thành lãi/lỗ: Doanh thu thu đồng nào, Giá vốn trả đồng nào, Nợ vay VND hay USD?"),
    ("Gọng Kìm Vĩ Mô & Đánh Đổi (Trade-off)", "Mọi chính sách đều có cái giá phải trả: giữ tỷ giá vs giữ lãi suất thấp, kìm lạm phát vs cứu tăng trưởng"),
    ("Phản Xạ Ngành: Hưởng Lợi vs Bị Kẹp vs Phòng Thủ", "Phân loại cổ phiếu theo độ thiết yếu hàng hóa (độ co giãn cầu, trading down) và rủi ro thuế quan"),
    ("Thám tử Báo cáo Tài chính", "Soi dòng tiền thật vs lợi nhuận sổ sách, hàng tồn kho và áp lực lãi vay trên BCTC"),
    ("Quyền Lực Thương Mại & Lợi Thế So Sánh", "Đọc tin thuế quan qua cán cân đàm phán, chi phí thay thế và đường dây tỷ giá -> doanh nghiệp"),
    ("Bẫy Tâm Lý & Số Liệu Thật vs Cảm Nhận", "Tách bạch cảm nhận chi tiêu cá nhân, số liệu thống kê (CPI, xuất khẩu) và kịch bản dự báo"),
    ("Tư Duy Phản Biện Đa Chiều (Bull vs Bear)", "Đặt 2 góc nhìn đối lập (phe lạc quan vs phe thận trọng) và 1 câu hỏi phản xạ nhanh cho sự kiện nóng"),
]


def _today_brain_theme(market_data: dict[str, Any]) -> tuple[str, str]:
    try:
        dt = datetime.fromisoformat(market_data["generated_at"])
        idx = dt.astimezone(VN_TZ).weekday()
    except Exception:
        idx = datetime.now(VN_TZ).weekday()
    return BRAIN_BOOSTER_THEMES[idx % len(BRAIN_BOOSTER_THEMES)]


def _fmt_num(val: float | int | None, is_index: bool = False) -> str:
    if val is None:
        return "chưa có dữ liệu"
    if is_index:
        return f"{val:,.2f}".replace(",", ".")
    return f"{val:,.0f}".replace(",", ".")


def _fmt_spoken_pct(pct: float) -> str:
    direction = "tăng" if pct > 0 else ("giảm" if pct < 0 else "đi ngang")
    return f"{direction} {abs(pct):.2f} phần trăm".replace(".", " phẩy ")


def _build_case_study_walkthrough(lesson: dict[str, Any], stock: dict[str, Any] | None) -> str:
    if not stock:
        return lesson["concept_plain"]

    sym = stock["symbol"]
    name = stock["name"]
    price_str = _fmt_num(stock["close"], is_index=False)
    chg_str = _fmt_spoken_pct(stock["change_pct"])
    c = stock["candle"]

    candle_desc = (
        "một cây nến Doji thân rất mảnh, thể hiện phe Mua và phe Bán đang giằng co ngang ngửa"
        if c["is_doji"]
        else (
            "một cây nến Xanh, tức giá đóng cửa cao hơn lúc mở cửa"
            if c["color"] == "green"
            else "một cây nến Đỏ, tức cuối phiên giá bị bán thấp hơn lúc mở cửa"
        )
    )
    if c["is_hammer"]:
        candle_desc += ", đặc biệt có phần râu dưới khá dài cho thấy có lực đỡ khi giá giảm xuống thấp"
    elif c["is_shooting_star"]:
        candle_desc += ", kèm râu trên dài cho thấy khi giá kéo lên cao đã gặp áp lực chốt lời"

    ma20_desc = ""
    if stock["ma20"]:
        rel = "nằm trên" if stock["signals"]["above_ma20"] else "đang nằm dưới"
        ma20_desc = f" Giá hiện {rel} đường trung bình 20 ngày (MA20 ở mức {_fmt_num(stock['ma20'])} đồng)."

    return (
        f"Để dễ hình dung, bạn hãy mở biểu đồ mã {sym} ({name}) trong bản tin hôm nay. "
        f"Phiên gần nhất {sym} đóng cửa ở mức {price_str} đồng, {chg_str}. "
        f"Nhìn cây nến cuối cùng bên phải: đây là {candle_desc}.{ma20_desc} "
        f"Thanh khoản đạt khoảng {stock['vol_ratio']:.1f} lần mức trung bình 20 ngày, và chỉ số RSI đang ở mức {stock['rsi14']:.0f}."
    )


def _generate_local_briefing(
    market_data: dict[str, Any],
    news: list[dict[str, Any]],
    lesson: dict[str, Any],
    case_stock: dict[str, Any] | None,
) -> dict[str, Any]:
    """Deterministic, accurate, plain-Vietnamese tutor script when Gemini API key is not configured."""
    vni = market_data["vnindex"]
    date_vn = market_data["generated_date_vn"]
    trade_date_vn = market_data["market_trade_date_vn"]
    session = market_data.get("session", "morning")
    session_label = market_data.get("session_label", "🌅 Bản Sáng" if session == "morning" else "🌙 Bản Tối")
    greet = "Chào buổi sáng" if session == "morning" else "Chào buổi tối"

    if market_data["is_weekend_or_closed"]:
        intro_market_note = (
            f"{greet}! Hôm nay là {date_vn}, sàn chứng khoán Việt Nam đang nghỉ giao dịch, "
            f"vì vậy chúng ta cùng nhìn lại bức tranh phiên gần nhất ngày {trade_date_vn} "
            f"kết hợp tin vĩ mô mới nhất và bài học hôm nay."
        )
    else:
        intro_market_note = (
            f"{greet} bạn! Hôm nay là {date_vn} ({session_label}). Đây là bản tin kinh tế – chính trị, "
            f"tập nghe Tiếng Anh và học Phân tích kỹ thuật theo dữ liệu phiên {trade_date_vn}."
        )

    # Part 1: News digest
    top_news = news[:3]
    if top_news:
        news_spoken_parts = ["Phần một: Điểm tin kinh tế và chính trị đáng chú ý."]
        for idx, art in enumerate(top_news, 1):
            news_spoken_parts.append(
                f"Tin thứ {idx} từ {art['source']}: {art['title']}. "
                f"Ý nghĩa cho người mới: {art['beginner_meaning']}"
            )
        news_spoken = " ".join(news_spoken_parts)
    else:
        news_spoken = "Phần một: Hôm nay chưa có biến động tin tức vĩ mô lớn từ các nguồn theo dõi."

    # Part 2: Market & Watchlist
    vni_chg = _fmt_spoken_pct(vni["change_pct"])
    vni_pos = "trên" if vni["signals"]["above_ma20"] else "dưới"
    macro_bits = []
    for m in market_data["macro"][:3]:
        if m.get("close") is not None:
            macro_bits.append(f"{m['label']} ở mức {m['close']} ({_fmt_spoken_pct(m['change_pct'])})")
    macro_text = (". Trên thế giới, " + "; ".join(macro_bits)) if macro_bits else ""

    stocks = market_data["stocks"]
    movers = sorted(stocks, key=lambda s: abs(s["change_pct"]), reverse=True)[:3]
    mover_lines = []
    for st in movers:
        mover_lines.append(
            f"Mã {st['symbol']} {st['name']} đóng cửa {_fmt_num(st['close'])} đồng, {_fmt_spoken_pct(st['change_pct'])}. "
            f"Trạng thái hiện tại: {st['status_label']}. {st['beginner_note']}"
        )

    market_spoken = (
        f"Phần hai: Soi thị trường chứng khoán. Chỉ số VN-Index phiên {trade_date_vn} đóng cửa ở {vni['close']:.2f} điểm, "
        f"{vni_chg}, hiện đang đứng {vni_pos} đường trung bình 20 ngày. "
        f"Đánh giá chung: {vni['beginner_note']}{macro_text}. "
        f"Trong danh sách theo dõi hôm nay: " + " ".join(mover_lines)
    )

    # Part 3: TA Lesson on Real Chart
    walkthrough = _build_case_study_walkthrough(lesson, case_stock)
    theme_name, theme_focus = _today_brain_theme(market_data)
    sym = case_stock["symbol"] if case_stock else "VN-Index"
    brain_booster = {
        "theme": theme_name,
        "title": f"{theme_name}: Nhìn sâu sau con số phiên {trade_date_vn}",
        "insight": (
            f"Chủ đề hôm nay là {theme_name} ({theme_focus}). "
            f"Khi thấy thị trường hoặc cổ phiếu {sym} biến động, đừng chỉ nhìn giá xanh hay đỏ hôm nay mà hãy hỏi: "
            f"dòng tiền có đi kèm khối lượng thật không, và rủi ro ngược lại nếu tin xấu xuất hiện là gì? "
            f"Giữ thói quen đặt câu hỏi phản biện 2 chiều mỗi ngày sẽ giúp bạn tránh bẫy đám đông và nhớ bài rất lâu."
        ),
    }

    ta_spoken = (
        f"Phần ba: Mỗi ngày một chiêu Phân tích kỹ thuật. Chủ đề hôm nay là {lesson['title']}. "
        f"Kiến thức cốt lõi bạn cần nhớ: {lesson['concept_plain']} "
        f"Bây giờ hãy áp dụng ngay lên biểu đồ thật: {walkthrough} "
        f"Cuối cùng là góc thông não hôm nay với chủ đề {theme_name}. {brain_booster['insight']} "
        f"Sau khi nghe xong, bạn lướt xuống làm bài tập trắc nghiệm nhanh nhé. Chúc bạn một ngày nhiều năng lượng!"
    )

    podcast_script = f"{intro_market_note}\n\n{news_spoken}\n\n{market_spoken}\n\n{ta_spoken}"

    sym_chg = case_stock["change_pct"] if case_stock else vni["change_pct"]
    english_summary = {
        "headline_en": f"Daily Market & TA Recap ({date_vn})",
        "market_summary_en": (
            f"On trading day {trade_date_vn}, Vietnam's VN-Index closed at {vni['close']:.2f} points "
            f"({vni['change_pct']:+.2f}%). The index is currently {'above' if vni['signals']['above_ma20'] else 'below'} "
            f"its 20-day moving average (MA20), showing a '{vni['status_label']}' short-term mood."
        ),
        "ta_lesson_en": (
            f"Today's Technical Analysis focus is {lesson['title']}. "
            f"We look at {sym} ({sym_chg:+.2f}%) to see how buyers and sellers reacted on the daily candlestick chart."
        ),
        "listening_script_en": (
            f"Hello and welcome to your daily English listening practice for {date_vn}. "
            f"Let us look at the market in simple words. On {trade_date_vn}, Vietnam's main stock index, "
            f"VN-Index, closed at {vni['close']:.2f} points, changing {vni['change_pct']:+.2f} percent. "
            f"In global news, investors are watching interest rates and the US dollar exchange rate closely. "
            f"When rates stay high, big money becomes careful. Today we also study {sym}, which moved {sym_chg:+.2f} percent. "
            f"Remember today's simple chart rule: look at the candle color and the trading volume to see if buyers are strong. "
            f"Keep practicing a few minutes every day, and you will understand both finance and English much better. See you tomorrow!"
        ),
        "vocab": [
            {"term": "Candlestick", "vn": "Nến Nhật", "meaning": "Thanh biểu đồ thể hiện giá mở, đóng, cao nhất và thấp nhất trong ngày."},
            {"term": "Support", "vn": "Vùng hỗ trợ (Sàn)", "meaning": "Mức giá thấp mà trước đó người mua thường vào đỡ giá."},
            {"term": "Resistance", "vn": "Vùng kháng cự (Trần)", "meaning": "Mức giá cao mà trước đó người bán hay chốt lời."},
            {"term": "Volume", "vn": "Khối lượng giao dịch", "meaning": "Tổng số cổ phiếu được mua bán trong phiên (đo dòng tiền)."},
            {"term": "Moving Average (MA20)", "vn": "Đường trung bình 20 ngày", "meaning": "Mức giá đóng cửa trung bình 20 phiên gần nhất để xem xu hướng."},
        ],
    }

    return {
        "mode": "local_tutor_engine",
        "headline": f"{session_label} ngày {date_vn} (Phiên {trade_date_vn})",
        "intro_note": intro_market_note,
        "podcast_script": podcast_script,
        "case_walkthrough": walkthrough,
        "brain_booster": brain_booster,
        "english_summary": english_summary,
    }


def _generate_gemini_briefing(
    market_data: dict[str, Any],
    news: list[dict[str, Any]],
    lesson: dict[str, Any],
    case_stock: dict[str, Any] | None,
) -> dict[str, Any]:
    """Use Gemini API strictly grounded in fetched market & news JSON."""
    from google import genai

    compact_stocks = [
        {
            "symbol": s["symbol"],
            "name": s["name"],
            "close": s["close"],
            "change_pct": s["change_pct"],
            "vol_ratio": s["vol_ratio"],
            "ma20": s["ma20"],
            "rsi14": s["rsi14"],
            "status": s["status_label"],
            "note": s["beginner_note"],
        }
        for s in market_data["stocks"]
    ]
    compact_news = [
        {"source": n["source"], "category": n["category"], "title": n["title"], "summary": n["summary"]}
        for n in news[:5]
    ]

    session = market_data.get("session", "morning")
    session_label = market_data.get("session_label", "🌅 Bản Sáng")
    theme_name, theme_focus = _today_brain_theme(market_data)
    prompt_payload = {
        "today_vn": market_data["generated_date_vn"],
        "session": session,
        "session_label": session_label,
        "market_trade_date_vn": market_data["market_trade_date_vn"],
        "is_weekend_or_closed": market_data["is_weekend_or_closed"],
        "today_brain_booster_theme": {"theme": theme_name, "focus": theme_focus},
        "vnindex": {
            "close": market_data["vnindex"]["close"],
            "change_pct": market_data["vnindex"]["change_pct"],
            "rsi14": market_data["vnindex"]["rsi14"],
            "above_ma20": market_data["vnindex"]["signals"]["above_ma20"],
            "note": market_data["vnindex"]["beginner_note"],
        },
        "macro": market_data["macro"],
        "watchlist": compact_stocks,
        "news": compact_news,
        "today_ta_lesson": {
            "title": lesson["title"],
            "concept_plain": lesson["concept_plain"],
            "case_stock_symbol": case_stock["symbol"] if case_stock else None,
            "case_stock_data": next((c for c in compact_stocks if case_stock and c["symbol"] == case_stock["symbol"]), None),
        },
    }

    system_prompt = (
        "Bạn là một anh gia sư tài chính & phân tích kỹ thuật (TA) có phong cách DÍ DỎM, DÙNG TỪ NGỮ CƠ BẢN ĐỜI THƯỜNG CỰC DỄ HIỂU nhưng TƯ DUY VĨ MÔ SÂU SẮC dành cho NGƯỜI MỚI BẮT ĐẦU (F0). Tránh dùng từ chuyên ngành khó hiểu mà không giải thích ngay bằng ngôn ngữ bình dân.\n"
        "Hãy dựa 100% vào JSON dữ liệu thật dưới đây (TUYỆT ĐỐI KHÔNG tự bịa số liệu giá hay tin tức ngoài JSON) để viết:\n"
        "1) 'headline': tiêu đề ngắn gọn, bắt tai có ngày và ghi rõ buổi Sáng hoặc Tối (dựa theo session_label).\n"
        "2) 'intro_note': 2-3 câu mở đầu vui vẻ phù hợp thời điểm (nếu session=='morning': chào buổi sáng nạp năng lượng, nhấn mạnh tin Mỹ/Vàng/tỷ giá đêm qua trước giờ mở cửa; nếu session=='evening': chào buổi tối đi học/làm về, tổng kết phiên Việt Nam vừa đóng cửa và ôn bài nhẹ nhàng).\n"
        "3) 'news_insights': danh sách 4-5 tin nổi bật từ JSON, mỗi tin gồm: 'title', 'so_what' (KHÔNG viết hời hợt, viết bằng từ cơ bản dễ hiểu nhưng BẮT BUỘC giải thích đủ 3 lớp theo mạch Vĩ mô -> Tiền tệ -> Doanh nghiệp: (a) Chuyện gì xảy ra & cái giá đánh đổi/trade-off đằng sau chính sách (tách bạch giữa số liệu thật trong JSON và kịch bản giả định nếu... thì...), (b) Tác động dây chuyền về Việt Nam qua gọng kìm tỷ giá USD/VND – lãi suất NHNN – lạm phát/nguồn cung – dòng vốn ngoại, (c) Áp bộ lọc 3 dòng KQKD [Doanh thu thu USD/VND & độ thiết yếu hàng hóa (co giãn cầu, trading down) | Giá vốn nội địa hay nhập USD | Nợ vay VND/USD] để chỉ rõ nhóm cổ phiếu Việt Nam nào HƯỞNG LỢI NGƯỢC, nhóm nào PHÒNG THỦ và nhóm nào BỊ KẸP), 'tone' ('positive'|'caution'|'neutral').\n"
        "4) 'market_deep_dive': 5-6 câu giải thích bằng ngôn ngữ bình dân bức tranh VN-Index & watchlist (vì sao dòng tiền chọn nhóm này, tránh nhóm kia dựa trên đường giá trung bình 20 ngày, độ nóng RSI, khối lượng và vị thế hưởng lợi/bị kẹp theo vĩ mô).\n"
        "5) 'case_walkthrough': 5-6 câu hướng dẫn cực kỳ dễ hiểu từng bước để người mới nhìn vào biểu đồ mã minh họa của bài học TA hôm nay (chỉ rõ giá mở/đóng cửa, râu nến, đường trung bình, khối lượng và tâm lý người mua/bán).\n"
        "6) 'uni_exam_examples': danh sách 2 ví dụ thực tế (mỗi ví dụ là 1 object {'subject': '...', 'concept': '...', 'essay_example': '...'}) liên hệ TRỰC TIẾP tin tức hoặc cổ phiếu hôm nay theo tư duy liên môn vào 2 môn trong nhóm: [Kinh tế vĩ mô, Kinh tế quốc tế, Lý thuyết tài chính tiền tệ, Kinh tế vi mô, Nguyên lý kế toán, Quản trị tài chính, Lập dự án đầu tư, Hệ thống thông tin kế toán (AIS)] để vừa dùng thi tự luận vừa rèn phản xạ nối dây.\n"
        "7) 'english_summary': 1 object gồm {'headline_en': '...', 'market_summary_en': '3-4 câu tiếng Anh cơ bản tóm tắt diễn biến thị trường & tin chính', 'ta_lesson_en': '2-3 câu tiếng Anh đơn giản giải thích bài học Phân tích kỹ thuật hôm nay', 'listening_script_en': 'đoạn văn 140-170 từ tiếng Anh CƠ BẢN, CÂU NGẮN RÕ RÀNG dùng để NGƯỜI MỚI TẬP LUYỆN NGHE TIẾNG ANH hàng ngày về chính bản tin kinh tế, ảnh hưởng tới Việt Nam và cổ phiếu minh họa hôm nay (không markdown)', 'vocab': danh sách 5 object {'term': '...', 'vn': '...', 'meaning': 'giải thích ngắn tiếng Việt dễ hiểu'} gồm 5 từ vựng xuất hiện trong bài nghe tiếng Anh}.\n"
        "8) 'brain_booster': 1 object gồm {'theme': tên chủ đề trong today_brain_booster_theme, 'title': tiêu đề ngắn gọn thật cuốn, 'insight': '4-5 câu ĐẮT GIÁ, sắc sảo bằng từ ngữ bình dân gắn đúng chủ đề today_brain_booster_theme vào một cổ phiếu hoặc tin tức thật hôm nay (áp dụng bộ lọc 3 dòng KQKD hoặc gọng kìm tỷ giá – lãi suất – thuế quan), VÀ KẾT THÚC bằng 1 câu đố phản xạ nhanh kiểu: \"Thử đoán xem nếu [kịch bản vĩ mô thay đổi] thì [một ngành/mô hình doanh nghiệp cụ thể] sẽ hưởng lợi, phòng thủ hay bị kẹp?\"'}.\n"
        "9) 'podcast_script': kịch bản đọc Audio tiếng Việt DÙNG TỪ CƠ BẢN DỄ NGHE DỄ HIỂU, NHÍ NHẢNH, DÍ DỎM (950-1.150 từ, KHÔNG dùng ký tự markdown như ** hay #, viết số thập phân bằng dấu phẩy để đọc tự nhiên). Nối mạch mượt từ tin thế giới -> đánh đổi chính sách (trade-off) -> gọng kìm tỷ giá/lãi suất Việt Nam -> lọc 3 dòng KQKD (thu đồng nào, chi đồng nào, nợ đồng nào) để gọi tên ngành hưởng lợi/bị kẹp, và kết thúc bằng phần 'Góc thông não' kèm 1 câu đố phản xạ nhanh từ 'brain_booster'.\n\n"
        "Trả về ĐÚNG 1 JSON object hợp lệ (không bọc markdown ```json).\n\n"
        f"DỮ LIỆU THẬT:\n{json.dumps(prompt_payload, ensure_ascii=False)}"
    )

    client = genai.Client(api_key=GEMINI_API_KEY, http_options={"api_version": "v1beta", "timeout": 90000})
    seen: set[str] = set()
    last_err: Exception | None = None
    for model_name in GEMINI_FALLBACK_MODELS:
        if model_name in seen:
            continue
        seen.add(model_name)
        try:
            resp = client.models.generate_content(model=model_name, contents=system_prompt)
            raw = (resp.text or "").strip()
            if raw.startswith("```"):
                raw = raw.strip("`").lstrip("json").strip()
            parsed = json.loads(raw, strict=False)
            parsed["mode"] = f"gemini:{model_name}"
            print(f"[AI] Briefing generated via {model_name}.")
            return parsed
        except Exception as exc:
            print(f"[WARN] Model {model_name} failed ({exc}), trying next fallback...")
            last_err = exc

    raise RuntimeError(f"All Gemini models failed: {last_err}")


def build_daily_briefing(
    market_data: dict[str, Any],
    news: list[dict[str, Any]],
    lesson: dict[str, Any],
    case_stock: dict[str, Any] | None,
) -> dict[str, Any]:
    """Generate briefing & spoken script, using Gemini when available and deterministic engine as fallback."""
    if GEMINI_API_KEY:
        try:
            result = _generate_gemini_briefing(market_data, news, lesson, case_stock)
            if result.get("podcast_script"):
                return result
        except Exception as exc:
            print(f"[WARN] Gemini generation failed, falling back to local tutor engine: {exc}")

    return _generate_local_briefing(market_data, news, lesson, case_stock)
