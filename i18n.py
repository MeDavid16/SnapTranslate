"""Interface translations for SnapTranslate.

Usage:  _(key, **fmt)  - text in the current interface language."""

UI_LANGS = [("en", "English"), ("zh-CN", "简体中文"), ("zh-TW", "繁體中文"),
            ("es", "Español"), ("ko", "한국어"), ("ja", "日本語")]

# key: (en, zh-CN, zh-TW, es, ko, ja)
_S = {
    # ---------------------------------------------------------------- menus
    "menu.file": ("File", "文件", "檔案", "Archivo", "파일", "ファイル"),
    "menu.settings": ("Settings", "设置", "設定", "Configuración", "설정", "設定"),
    "menu.help": ("Help", "帮助", "說明", "Ayuda", "도움말", "ヘルプ"),
    "menu.language": ("🌐 Language", "🌐 语言", "🌐 語言", "🌐 Idioma", "🌐 언어",
                      "🌐 言語"),
    "menu.donate": ("♥ Donate to author", "♥ 捐助作者", "♥ 贊助作者",
                    "♥ Donar al autor", "♥ 개발자 후원", "♥ 作者に寄付"),
    "file.translate": ("Translate an area", "翻译区域", "翻譯區域",
                       "Traducir un área", "영역 번역", "範囲を翻訳"),
    "file.repeat": ("Repeat last area", "重复上次区域", "重複上次區域",
                    "Repetir la última área", "마지막 영역 다시 번역",
                    "前回の範囲をもう一度"),
    "file.copy_last": ("Copy last translation", "复制上次翻译", "複製上次翻譯",
                       "Copiar la última traducción", "마지막 번역 복사",
                       "前回の翻訳をコピー"),
    "file.history": ("History…", "历史记录…", "歷史記錄…", "Historial…", "기록…",
                     "履歴…"),
    "file.exit": ("Exit", "退出", "結束", "Salir", "종료", "終了"),
    "set.hotkey": ("Translate hotkey", "翻译快捷键", "翻譯快速鍵",
                   "Atajo para traducir", "번역 단축키", "翻訳ショートカット"),
    "set.repeat_hotkey": ("Repeat-area hotkey", "重复区域快捷键", "重複區域快速鍵",
                          "Atajo para repetir área", "영역 반복 단축키",
                          "範囲くり返しショートカット"),
    "set.hotkeys_on": ("Hotkeys enabled", "启用快捷键", "啟用快速鍵",
                       "Atajos activados", "단축키 사용", "ショートカットを有効にする"),
    "hotkey.off": ("Off", "关闭", "關閉", "Desactivado", "끄기", "オフ"),
    "set.show": ("Show translation", "翻译显示方式", "翻譯顯示方式",
                 "Mostrar traducción", "번역 표시 방식", "翻訳の表示"),
    "show.overlay": ("Replace the text in place", "原位替换文字", "原位替換文字",
                     "Reemplazar el texto en su lugar", "원래 자리에서 바꾸기",
                     "その場で置き換える"),
    "show.side": ("Side by side", "并排显示", "並排顯示", "Lado a lado", "나란히 보기",
                  "横に並べる"),
    "show.stacked": ("Stacked (above or below)", "上下堆叠", "上下堆疊",
                     "Apilado (arriba o abajo)", "위아래로 보기", "上下に並べる"),
    "show.original": ("Original only", "仅原文", "僅原文", "Solo el original", "원문만",
                      "原文のみ"),
    "show.card": ("In a text card below the area", "在区域下方的文字卡片中",
                  "在區域下方的文字卡片中", "En una tarjeta de texto debajo del área",
                  "영역 아래 텍스트 카드로", "範囲の下のテキストカードに"),
    "set.style": ("Text style", "文字样式", "文字樣式", "Estilo del texto",
                  "글자 스타일", "文字のスタイル"),
    "style.match": ("Match the page colors", "匹配页面颜色", "配合頁面顏色",
                    "Igualar los colores de la página", "페이지 색상에 맞춤",
                    "ページの色に合わせる"),
    "style.contrast": ("High contrast", "高对比度", "高對比", "Alto contraste",
                       "고대비", "ハイコントラスト"),
    "style.bold": ("Bold text", "粗体文字", "粗體文字", "Texto en negrita",
                   "굵은 글씨", "太字"),
    "set.size": ("Text size", "文字大小", "文字大小", "Tamaño del texto", "글자 크기",
                 "文字サイズ"),
    "size.small": ("Small", "小", "小", "Pequeño", "작게", "小"),
    "size.normal": ("Normal", "正常", "正常", "Normal", "보통", "標準"),
    "size.large": ("Large", "大", "大", "Grande", "크게", "大"),
    "size.xlarge": ("Extra large", "特大", "特大", "Muy grande", "아주 크게", "特大"),
    "set.topmost": ("Keep this window on top", "窗口置顶", "視窗置頂",
                    "Mantener esta ventana encima", "이 창을 항상 위에",
                    "このウィンドウを常に手前に表示"),
    "set.autostart": ("Start with Windows", "开机时启动", "開機時啟動",
                      "Iniciar con Windows", "Windows 시작 시 실행",
                      "Windows の起動時に開始"),
    "help.howto": ("How to use", "使用方法", "使用方法", "Cómo usar", "사용 방법",
                   "使い方"),
    "help.log": ("Open error log folder", "打开错误日志文件夹", "開啟錯誤記錄資料夾",
                 "Abrir la carpeta del registro de errores", "오류 로그 폴더 열기",
                 "エラーログのフォルダーを開く"),
    "help.about": ("About {app}", "关于 {app}", "關於 {app}", "Acerca de {app}",
                   "{app} 정보", "{app} について"),
    # ----------------------------------------------------------- main window
    "lang.Auto": ("Auto-detect", "自动检测", "自動偵測", "Detectar idioma", "자동 감지",
                  "自動検出"),
    "body.style": ("Style", "风格", "風格", "Estilo", "스타일", "スタイル"),
    "tstyle.literal": ("Literal", "直译", "直譯", "Literal", "직역", "直訳"),
    "tstyle.natural": ("Natural", "自然", "自然", "Natural", "자연스럽게", "自然"),
    "tstyle.conversational": ("Conversational", "口语", "口語", "Conversacional",
                              "대화체", "会話調"),
    "tstyle.professional": ("Professional", "正式", "正式", "Profesional", "격식체",
                            "ビジネス"),
    "tstyle.localized": ("Localized", "本地化", "在地化", "Localizado", "현지화",
                         "ローカライズ"),
    "bar.view": ("View", "视图", "檢視", "Vista", "보기", "表示"),
    "set.engine": ("Translation engine", "翻译引擎", "翻譯引擎", "Motor de traducción",
                   "번역 엔진", "翻訳エンジン"),
    "engine.google": ("Google Translate (free)", "Google 翻译（免费）",
                      "Google 翻譯（免費）", "Google Translate (gratis)",
                      "Google 번역 (무료)", "Google 翻訳（無料）"),
    "engine.claude": ("Claude AI – understands context (your API key)",
                      "Claude AI – 理解上下文（使用您的 API 密钥）",
                      "Claude AI – 理解上下文（使用您的 API 金鑰）",
                      "Claude AI – entiende el contexto (tu clave de API)",
                      "Claude AI – 문맥 이해 (내 API 키)",
                      "Claude AI – 文脈を理解（自分の API キー）"),
    "set.ai": ("AI translation settings…", "AI 翻译设置…", "AI 翻譯設定…",
               "Ajustes de traducción con IA…", "AI 번역 설정…", "AI 翻訳の設定…"),
    "ai.title": ("AI translation", "AI 翻译", "AI 翻譯", "Traducción con IA", "AI 번역",
                 "AI 翻訳"),
    "ai.intro": (
        "Claude AI reads the whole capture before translating, so names, terms, "
        "jokes and idioms come out right, and it follows the style you pick "
        "(literal, natural, conversational, professional or localized).\n\n"
        "It uses your own Anthropic API key. Anthropic bills you per use – usually "
        "a fraction of a cent per capture. The text of each capture is sent to "
        "Anthropic; screenshots never leave your PC.",
        "Claude AI 会先阅读整个截取区域再翻译，因此人名、术语、笑话和习语都能译得准确，"
        "并可按您选择的风格翻译（直译、自然、口语、正式或本地化）。\n\n"
        "它使用您自己的 Anthropic API 密钥，由 Anthropic 按用量收费，通常每次不到一美分。"
        "每次截取的文字会发送给 Anthropic；截图不会离开您的电脑。",
        "Claude AI 會先閱讀整個擷取區域再翻譯，因此人名、術語、笑話和慣用語都能譯得準確，"
        "並可依您選擇的風格翻譯（直譯、自然、口語、正式或在地化）。\n\n"
        "它使用您自己的 Anthropic API 金鑰，由 Anthropic 依用量收費，通常每次不到一美分。"
        "每次擷取的文字會傳送給 Anthropic；螢幕截圖不會離開您的電腦。",
        "Claude AI lee toda la captura antes de traducir, así que los nombres, términos, "
        "chistes y modismos salen bien, y sigue el estilo que elijas (literal, natural, "
        "conversacional, profesional o localizado).\n\n"
        "Usa tu propia clave de API de Anthropic. Anthropic te cobra por uso, normalmente "
        "una fracción de centavo por captura. El texto de cada captura se envía a "
        "Anthropic; las capturas de pantalla nunca salen de tu PC.",
        "Claude AI는 번역하기 전에 캡처 전체를 읽기 때문에 이름, 용어, 농담, 관용어를 "
        "정확하게 옮기고, 선택한 스타일(직역, 자연스럽게, 대화체, 격식체, 현지화)을 따릅니다.\n\n"
        "본인의 Anthropic API 키를 사용하며, Anthropic이 사용량에 따라 요금을 청구합니다"
        "(보통 캡처당 1센트 미만). 각 캡처의 텍스트가 Anthropic으로 전송되며, "
        "스크린샷은 PC 밖으로 나가지 않습니다.",
        "Claude AI は翻訳の前にキャプチャ全体を読むので、名前・用語・ジョーク・慣用句を"
        "正しく訳し、選んだスタイル（直訳・自然・会話調・ビジネス・ローカライズ）に従います。\n\n"
        "ご自身の Anthropic API キーを使い、料金は Anthropic から使用量に応じて請求されます"
        "（通常 1 回あたり 1 セント未満）。各キャプチャの文字は Anthropic に送信されますが、"
        "スクリーンショットが PC の外に出ることはありません。"),
    "ai.key": ("API key", "API 密钥", "API 金鑰", "Clave de API", "API 키", "API キー"),
    "ai.show": ("Show", "显示", "顯示", "Mostrar", "표시", "表示"),
    "ai.get": ("Get a key…", "获取密钥…", "取得金鑰…", "Obtener una clave…",
               "키 발급받기…", "キーを取得…"),
    "ai.test": ("Test key", "测试密钥", "測試金鑰", "Probar la clave", "키 테스트",
                "キーをテスト"),
    "ai.testing": ("Testing…", "正在测试…", "正在測試…", "Probando…", "테스트 중…",
                   "テスト中…"),
    "ai.ok": ("The key works.", "密钥可以使用。", "金鑰可以使用。", "La clave funciona.",
              "키가 작동합니다.", "キーは有効です。"),
    "ai.bad": ("That key didn't work: {e}", "该密钥无法使用：{e}", "此金鑰無法使用：{e}",
               "Esa clave no funcionó: {e}", "이 키를 사용할 수 없습니다: {e}",
               "このキーは使えません：{e}"),
    "ai.use": ("Use Claude AI for translation", "使用 Claude AI 翻译",
               "使用 Claude AI 翻譯", "Usar Claude AI para traducir",
               "번역에 Claude AI 사용", "翻訳に Claude AI を使う"),
    "ai.need_key": ("Enter your API key first.", "请先输入您的 API 密钥。",
                    "請先輸入您的 API 金鑰。", "Primero escribe tu clave de API.",
                    "먼저 API 키를 입력하세요.", "先に API キーを入力してください。"),
    "btn.save": ("Save", "保存", "儲存", "Guardar", "저장", "保存"),
    "btn.cancel": ("Cancel", "取消", "取消", "Cancelar", "취소", "キャンセル"),
    "ask.style_needs_ai": (
        "Translation styles use Claude AI, which understands context. Google "
        "Translate has a single style.\n\nSet up AI translation now?",
        "翻译风格需要使用能理解上下文的 Claude AI，Google 翻译只有一种风格。\n\n现在设置 AI 翻译吗？",
        "翻譯風格需要使用能理解上下文的 Claude AI，Google 翻譯只有一種風格。\n\n現在設定 AI 翻譯嗎？",
        "Los estilos de traducción usan Claude AI, que entiende el contexto. Google "
        "Translate tiene un solo estilo.\n\n¿Configurar la traducción con IA ahora?",
        "번역 스타일은 문맥을 이해하는 Claude AI로 동작합니다. Google 번역은 스타일이 "
        "하나뿐입니다.\n\n지금 AI 번역을 설정할까요?",
        "翻訳スタイルは文脈を理解する Claude AI で使えます。Google 翻訳のスタイルは "
        "1 つだけです。\n\n今すぐ AI 翻訳を設定しますか？"),
    "err.ai_key": ("Claude AI didn't accept the API key – check it in Settings.",
                   "Claude AI 未接受 API 密钥，请在“设置”中检查。",
                   "Claude AI 未接受 API 金鑰，請在「設定」中檢查。",
                   "Claude AI no aceptó la clave de API; revísala en Ajustes.",
                   "Claude AI가 API 키를 받아들이지 않았습니다. 설정에서 확인하세요.",
                   "Claude AI が API キーを受け付けませんでした。設定を確認してください。"),
    "err.ai_fallback": ("Claude AI was unavailable, so Google Translate was used.",
                        "Claude AI 暂时无法使用，已改用 Google 翻译。",
                        "Claude AI 暫時無法使用，已改用 Google 翻譯。",
                        "Claude AI no estaba disponible; se usó Google Translate.",
                        "Claude AI를 사용할 수 없어 Google 번역을 사용했습니다.",
                        "Claude AI が使えなかったため、Google 翻訳を使いました。"),
    "toast.no_text_any": ("No text found in this area.", "此区域中没有找到文字。",
                          "此區域中沒有找到文字。", "No se encontró texto en esta área.",
                          "이 영역에서 텍스트를 찾지 못했습니다.",
                          "この範囲に文字が見つかりませんでした。"),
    "toast.nothing_any": ("Everything here is already in your language.",
                          "这里的内容已经是您的语言。", "這裡的內容已經是您的語言。",
                          "Todo aquí ya está en tu idioma.",
                          "여기 있는 내용은 이미 내 언어입니다.",
                          "ここはすでにあなたの言語です。"),
    "status.swap_auto": ("Choose a source language to swap.", "请先选择源语言再交换。",
                         "請先選擇來源語言再交換。",
                         "Elige un idioma de origen para intercambiar.",
                         "바꾸려면 원본 언어를 선택하세요.",
                         "入れ替えるには元の言語を選んでください。"),
    "toast.view_nofit": ("Not enough room for that view here – showing it in place.",
                         "这里空间不足，改为原位显示。", "這裡空間不足，改為原位顯示。",
                         "No hay espacio para esa vista aquí; se muestra en su lugar.",
                         "여기에는 공간이 부족해 원래 자리에 표시합니다.",
                         "ここでは場所が足りないため、その場に表示します。"),
    "set.appearance": ("Appearance", "外观", "外觀", "Apariencia", "모양", "外観"),
    "appear.window": ("Window style", "窗口风格", "視窗風格", "Estilo de ventana",
                      "창 스타일", "ウィンドウのスタイル"),
    "appear.theme": ("Theme", "主题", "主題", "Tema", "테마", "テーマ"),
    "appear.color": ("Accent color", "强调色", "強調色", "Color de acento", "강조 색상",
                     "アクセントカラー"),
    "wstyle.aurora": ("Aurora", "极光", "極光", "Aurora", "오로라", "オーロラ"),
    "wstyle.glass": ("Glass", "玻璃", "玻璃", "Cristal", "글래스", "ガラス"),
    "wstyle.neon": ("Neon", "霓虹", "霓虹", "Neón", "네온", "ネオン"),
    "mode.system": ("Match Windows", "跟随 Windows", "跟隨 Windows", "Igual que Windows",
                    "Windows 설정 따르기", "Windows に合わせる"),
    "mode.light": ("Light", "浅色", "淺色", "Claro", "밝게", "ライト"),
    "mode.dark": ("Dark", "深色", "深色", "Oscuro", "어둡게", "ダーク"),
    "pal.system": ("Windows accent color", "Windows 强调色", "Windows 強調色",
                   "Color de acento de Windows", "Windows 강조 색상",
                   "Windows のアクセントカラー"),
    "pal.blue": ("Blue", "蓝色", "藍色", "Azul", "파랑", "ブルー"),
    "pal.purple": ("Purple", "紫色", "紫色", "Morado", "보라", "パープル"),
    "pal.teal": ("Teal", "青色", "青色", "Verde azulado", "청록", "ティール"),
    "pal.emerald": ("Emerald", "翡翠绿", "翡翠綠", "Esmeralda", "에메랄드", "エメラルド"),
    "pal.sunset": ("Sunset", "日落橙", "日落橙", "Atardecer", "선셋", "サンセット"),
    "pal.rose": ("Rose", "玫瑰红", "玫瑰紅", "Rosa", "로즈", "ローズ"),
    "pal.graphite": ("Graphite", "石墨灰", "石墨灰", "Grafito", "그래파이트", "グラファイト"),
    "app.tagline": ("Box any text. Read it in your language.",
                    "框选文字，即刻读懂。", "框選文字，立即讀懂。",
                    "Enmarca cualquier texto y léelo en tu idioma.",
                    "글자를 드래그하면 바로 번역됩니다.",
                    "文字を囲むだけで、すぐに翻訳。"),
    "body.from": ("FROM", "源语言", "來源語言", "DE", "원문 언어", "翻訳元"),
    "body.to": ("TO", "目标语言", "目標語言", "A", "번역 언어", "翻訳先"),
    "body.translate": ("Translate an area", "翻译区域", "翻譯區域", "Traducir un área",
                       "영역 번역", "範囲を翻訳"),
    # --------------------------------------------------------------- status
    "status.ready": (
        "Ready. Press {hk} anywhere, then drag a box around the text.",
        "就绪。在任意位置按 {hk}，然后拖动框选文字。",
        "就緒。在任何地方按 {hk}，然後拖曳框選文字。",
        "Listo. Pulse {hk} en cualquier lugar y arrastre un recuadro alrededor del texto.",
        "준비 완료. 어디서든 {hk}를 누른 뒤 텍스트 주위를 드래그하세요.",
        "準備完了。どこでも {hk} を押して、文字を囲むようにドラッグします。"),
    "status.hotkeys_off": (
        "Hotkeys are off - use the button above.", "快捷键已关闭，请使用上方按钮。",
        "快速鍵已關閉，請使用上方按鈕。",
        "Los atajos están desactivados; use el botón de arriba.",
        "단축키가 꺼져 있습니다. 위의 버튼을 사용하세요.",
        "ショートカットはオフです。上のボタンを使ってください。"),
    "status.same_lang": (
        "From and To are the same language.", "源语言和目标语言相同。",
        "來源語言和目標語言相同。", "El idioma de origen y el de destino son iguales.",
        "원문 언어와 번역 언어가 같습니다.", "翻訳元と翻訳先が同じ言語です。"),
    "status.pick_two": (
        "Pick two different languages first.", "请先选择两种不同的语言。",
        "請先選擇兩種不同的語言。", "Primero elija dos idiomas diferentes.",
        "먼저 서로 다른 두 언어를 선택하세요.", "先に異なる2つの言語を選んでください。"),
    "status.not_available": (
        "⚠ Reading {lang} isn't available.", "⚠ 无法识别{lang}。", "⚠ 無法辨識{lang}。",
        "⚠ No se puede leer {lang}.", "⚠ {lang}을(를) 읽을 수 없습니다.",
        "⚠ {lang}を読み取れません。"),
    "status.autostart_on": (
        "SnapTranslate will start with Windows.", "SnapTranslate 将在开机时启动。",
        "SnapTranslate 將在開機時啟動。", "SnapTranslate se iniciará con Windows.",
        "SnapTranslate가 Windows 시작 시 실행됩니다.",
        "SnapTranslate は Windows の起動時に開始します。"),
    "status.autostart_off": (
        "SnapTranslate won't start with Windows.", "SnapTranslate 不会在开机时启动。",
        "SnapTranslate 不會在開機時啟動。", "SnapTranslate no se iniciará con Windows.",
        "SnapTranslate가 Windows 시작 시 실행되지 않습니다.",
        "SnapTranslate は Windows の起動時に開始しません。"),
    "status.autostart_store": (
        "Switch SnapTranslate on in Startup apps.", "请在“启动应用”中打开 SnapTranslate。",
        "請在「啟動應用程式」中開啟 SnapTranslate。",
        "Activa SnapTranslate en Aplicaciones de arranque.",
        "시작 앱에서 SnapTranslate를 켜세요.",
        "スタートアップ アプリで SnapTranslate をオンにしてください。"),
    "status.autostart_fail": (
        "Couldn't change the startup setting ({e}).", "无法更改开机启动设置（{e}）。",
        "無法變更開機啟動設定（{e}）。", "No se pudo cambiar la opción de inicio ({e}).",
        "시작 설정을 바꿀 수 없습니다({e}).", "起動時の設定を変更できませんでした（{e}）。"),
    "status.hotkey_fail": (
        "Couldn't register the hotkey - use the button.", "无法注册快捷键，请使用按钮。",
        "無法註冊快速鍵，請使用按鈕。", "No se pudo registrar el atajo; use el botón.",
        "단축키를 등록할 수 없습니다. 버튼을 사용하세요.",
        "ショートカットを登録できませんでした。ボタンを使ってください。"),
    "status.hotkey_taken": (
        "{keys} is already used by another program - pick another in Settings.",
        "{keys} 已被其他程序占用，请在“设置”中另选。",
        "{keys} 已被其他程式使用，請在「設定」中另選。",
        "{keys} ya lo usa otro programa; elija otro en Configuración.",
        "{keys}는 다른 프로그램이 사용 중입니다. 설정에서 다른 키를 고르세요.",
        "{keys} は別のプログラムで使われています。「設定」で別のキーを選んでください。"),
    "status.capture_fail": (
        "Screen capture failed ({e}).", "截屏失败（{e}）。", "擷取螢幕失敗（{e}）。",
        "No se pudo capturar la pantalla ({e}).", "화면 캡처 실패({e}).",
        "画面をキャプチャできませんでした（{e}）。"),
    "status.nothing_repeat": (
        "Nothing to repeat yet - translate an area first.",
        "还没有可重复的区域，请先翻译一个区域。", "還沒有可重複的區域，請先翻譯一個區域。",
        "Todavía no hay nada que repetir; traduzca primero un área.",
        "아직 반복할 영역이 없습니다. 먼저 영역을 번역하세요.",
        "まだくり返す範囲がありません。先に範囲を翻訳してください。"),
    "status.no_text_area": (
        "No text found in that area.", "该区域未找到文字。", "該區域找不到文字。",
        "No se encontró texto en esa área.", "해당 영역에서 텍스트를 찾지 못했습니다.",
        "その範囲に文字が見つかりませんでした。"),
    "status.nothing_to_translate": (
        "Nothing to translate in that area.", "该区域没有需要翻译的内容。",
        "該區域沒有需要翻譯的內容。", "No hay nada que traducir en esa área.",
        "해당 영역에 번역할 내용이 없습니다.", "その範囲に翻訳する内容がありません。"),
    "status.translated": (
        "Translated {n} lines in {t} s.", "已翻译 {n} 行，用时 {t} 秒。",
        "已翻譯 {n} 行，耗時 {t} 秒。", "Se tradujeron {n} líneas en {t} s.",
        "{n}줄을 {t}초 만에 번역했습니다.", "{n} 行を {t} 秒で翻訳しました。"),
    "status.translated_one": (
        "Translated 1 line in {t} s.", "已翻译 1 行，用时 {t} 秒。",
        "已翻譯 1 行，耗時 {t} 秒。", "Se tradujo 1 línea en {t} s.",
        "1줄을 {t}초 만에 번역했습니다.", "1 行を {t} 秒で翻訳しました。"),
    "status.some_failed": (
        "Some lines failed: {e}", "部分内容失败：{e}", "部分內容失敗：{e}",
        "Algunas líneas fallaron: {e}", "일부 줄 실패: {e}", "一部の行が失敗しました：{e}"),
    "status.copied_last": (
        "Last translation copied.", "已复制上次翻译。", "已複製上次翻譯。",
        "Se copió la última traducción.", "마지막 번역을 복사했습니다.",
        "前回の翻訳をコピーしました。"),
    "status.nothing_yet": (
        "Nothing translated yet.", "还没有翻译内容。", "還沒有翻譯內容。",
        "Todavía no hay traducciones.", "아직 번역한 내용이 없습니다.",
        "まだ翻訳がありません。"),
    "status.error": (
        "Something went wrong ({e}). Details were saved to the error log (Help menu).",
        "出现问题（{e}）。详细信息已保存到错误日志（“帮助”菜单）。",
        "發生問題（{e}）。詳細資訊已儲存到錯誤記錄（「說明」選單）。",
        "Algo salió mal ({e}). Los detalles se guardaron en el registro de errores "
        "(menú Ayuda).",
        "문제가 발생했습니다({e}). 자세한 내용은 오류 로그(도움말 메뉴)에 저장되었습니다.",
        "問題が発生しました（{e}）。詳細はエラーログ（ヘルプ メニュー）に保存されました。"),
    "status.engine_missing": (
        "The text-reading engine is missing. Please reinstall SnapTranslate.",
        "文字识别引擎缺失，请重新安装 SnapTranslate。",
        "文字辨識引擎遺失，請重新安裝 SnapTranslate。",
        "Falta el motor de lectura de texto. Vuelva a instalar SnapTranslate.",
        "텍스트 인식 엔진이 없습니다. SnapTranslate를 다시 설치하세요.",
        "文字認識エンジンが見つかりません。SnapTranslate を再インストールしてください。"),
    # ---------------------------------------------------------------- toasts
    "toast.reading": ("Reading text…", "正在识别文字…", "正在辨識文字…",
                      "Leyendo el texto…", "텍스트 읽는 중…", "文字を読み取り中…"),
    "toast.translating": ("Translating…", "正在翻译…", "正在翻譯…", "Traduciendo…",
                          "번역 중…", "翻訳中…"),
    "toast.no_text": (
        "No {lang} text found here. Try a bigger box, or check the From language.",
        "这里没有找到{lang}文字。请扩大框选范围，或检查源语言。",
        "這裡找不到{lang}文字。請擴大框選範圍，或檢查來源語言。",
        "No se encontró texto en {lang}. Pruebe con un recuadro más grande o revise "
        "el idioma de origen.",
        "여기에서 {lang} 텍스트를 찾지 못했습니다. 더 크게 선택하거나 원문 언어를 "
        "확인하세요.",
        "ここに{lang}の文字が見つかりません。範囲を広げるか、翻訳元の言語を確認して"
        "ください。"),
    "toast.nothing": (
        "Nothing to translate - that text has no {lang} words.",
        "无需翻译——这段文字中没有{lang}内容。", "無需翻譯——這段文字中沒有{lang}內容。",
        "No hay nada que traducir: ese texto no tiene palabras en {lang}.",
        "번역할 내용이 없습니다. 이 텍스트에는 {lang} 단어가 없습니다.",
        "翻訳する内容がありません。その文字に{lang}は含まれていません。"),
    "toast.copied_tr": ("Translation copied", "已复制译文", "已複製譯文",
                        "Traducción copiada", "번역을 복사했습니다", "翻訳をコピーしました"),
    "toast.copied": ("Copied", "已复制", "已複製", "Copiado", "복사됨", "コピーしました"),
    "selector.hint": (
        "Drag a box around the text  ·  Esc or right-click to cancel",
        "拖动鼠标框选文字  ·  按 Esc 或右键取消",
        "拖曳滑鼠框選文字  ·  按 Esc 或右鍵取消",
        "Arrastre un recuadro alrededor del texto  ·  Esc o clic derecho para cancelar",
        "텍스트 주위를 드래그하세요  ·  Esc 또는 오른쪽 클릭으로 취소",
        "文字を囲むようにドラッグ  ·  Esc または右クリックでキャンセル"),
    # ------------------------------------------------------- overlay / card
    "bar.original": ("Original", "原文", "原文", "Original", "원문", "原文"),
    "bar.translation": ("Translation", "译文", "譯文", "Traducción", "번역", "翻訳"),
    "bar.copy": ("Copy", "复制", "複製", "Copiar", "복사", "コピー"),
    "bar.magnify": ("🔍 Magnify", "🔍 放大镜", "🔍 放大鏡", "🔍 Lupa", "🔍 돋보기",
                    "🔍 拡大鏡"),
    "mag.hint": ("{z}×  ·  wheel: zoom  ·  M / Esc: close",
                 "{z}×  ·  滚轮：缩放  ·  M / Esc：关闭",
                 "{z}×  ·  滾輪：縮放  ·  M / Esc：關閉",
                 "{z}×  ·  rueda: zoom  ·  M / Esc: cerrar",
                 "{z}×  ·  휠: 확대/축소  ·  M / Esc: 닫기",
                 "{z}×  ·  ホイール：拡大縮小  ·  M / Esc：閉じる"),
    "card.show_original": ("Show original", "显示原文", "顯示原文", "Ver original",
                           "원문 보기", "原文を表示"),
    "card.show_translation": ("Show translation", "显示译文", "顯示譯文",
                              "Ver traducción", "번역 보기", "翻訳を表示"),
    "card.close": ("Close", "关闭", "關閉", "Cerrar", "닫기", "閉じる"),
    "hist.title": ("History", "历史记录", "歷史記錄", "Historial", "기록", "履歴"),
    "hist.copy": ("Copy translation", "复制译文", "複製譯文", "Copiar traducción",
                  "번역 복사", "翻訳をコピー"),
    "hist.clear": ("Clear history", "清除历史记录", "清除歷史記錄", "Borrar historial",
                   "기록 지우기", "履歴を消去"),
    "hist.empty": ("No translations yet.", "还没有翻译。", "還沒有翻譯。",
                   "Todavía no hay traducciones.", "아직 번역이 없습니다.",
                   "まだ翻訳がありません。"),
    "hist.original": ("— Original —", "— 原文 —", "— 原文 —", "— Original —",
                      "— 원문 —", "— 原文 —"),
    # --------------------------------------------------------------- errors
    "err.offline": (
        "No internet connection - couldn't reach the translation service.",
        "没有网络连接，无法访问翻译服务。", "沒有網路連線，無法連上翻譯服務。",
        "Sin conexión a Internet: no se pudo acceder al servicio de traducción.",
        "인터넷에 연결되어 있지 않아 번역 서비스에 접속할 수 없습니다.",
        "インターネットに接続されていないため、翻訳サービスに接続できません。"),
    "err.busy": (
        "The translation services are busy - try again in a minute.",
        "翻译服务繁忙，请稍后再试。", "翻譯服務忙碌中，請稍後再試。",
        "Los servicios de traducción están ocupados; inténtelo de nuevo en un minuto.",
        "번역 서비스가 바쁩니다. 잠시 후 다시 시도하세요.",
        "翻訳サービスが混み合っています。少ししてからもう一度お試しください。"),
    "err.service": (
        "The translation service returned an error ({code}).",
        "翻译服务返回错误（{code}）。", "翻譯服務傳回錯誤（{code}）。",
        "El servicio de traducción devolvió un error ({code}).",
        "번역 서비스에서 오류를 반환했습니다({code}).",
        "翻訳サービスがエラーを返しました（{code}）。"),
    "err.failed": (
        "Translation failed ({name}).", "翻译失败（{name}）。", "翻譯失敗（{name}）。",
        "La traducción falló ({name}).", "번역 실패({name}).",
        "翻訳に失敗しました（{name}）。"),
    "err.generic": (
        "Something went wrong: {e}", "出现问题：{e}", "發生問題：{e}",
        "Algo salió mal: {e}", "문제가 발생했습니다: {e}", "問題が発生しました：{e}"),
    # ----------------------------------------------------------- dialogs
    "help.text": (
        "1. Choose the From and To languages.\n"
        "2. Press {hk} anywhere (or click Translate an area).\n"
        "3. Drag a box around the text. Esc cancels.\n\n"
        "On the translation:\n"
        "  • Click it or press Esc to close\n"
        "  • Hold right-click (or press Original) to see the original\n"
        "  • A− / A+ or Ctrl + mouse wheel changes the text size\n"
        "  • 🔍 Magnify (or M) shows a magnifier; the mouse wheel zooms\n"
        "  • Copy puts the translation on the clipboard\n\n"
        "{rk} translates the same area again - handy for games, video subtitles "
        "and chats.\n\n"
        "Text is read on your PC; translation needs internet.",
        "1. 选择源语言和目标语言。\n"
        "2. 在任意位置按 {hk}（或点击“翻译区域”）。\n"
        "3. 拖动鼠标框选文字。按 Esc 取消。\n\n"
        "在译文上：\n"
        "  • 单击或按 Esc 关闭\n"
        "  • 按住右键（或点击“原文”）查看原文\n"
        "  • A− / A+ 或 Ctrl + 鼠标滚轮调整文字大小\n"
        "  • 🔍 放大镜（或按 M）显示放大镜；滚轮缩放\n"
        "  • “复制”把译文复制到剪贴板\n\n"
        "{rk} 重新翻译同一区域，适合游戏、视频字幕和聊天。\n\n"
        "文字识别在本机完成；翻译需要联网。",
        "1. 選擇來源語言和目標語言。\n"
        "2. 在任何地方按 {hk}（或點選「翻譯區域」）。\n"
        "3. 拖曳滑鼠框選文字。按 Esc 取消。\n\n"
        "在譯文上：\n"
        "  • 點一下或按 Esc 關閉\n"
        "  • 按住右鍵（或點選「原文」）查看原文\n"
        "  • A− / A+ 或 Ctrl + 滑鼠滾輪調整文字大小\n"
        "  • 🔍 放大鏡（或按 M）顯示放大鏡；滾輪縮放\n"
        "  • 「複製」把譯文複製到剪貼簿\n\n"
        "{rk} 重新翻譯同一區域，適合遊戲、影片字幕和聊天。\n\n"
        "文字辨識在本機完成；翻譯需要連網。",
        "1. Elija el idioma de origen y el de destino.\n"
        "2. Pulse {hk} en cualquier lugar (o haga clic en Traducir un área).\n"
        "3. Arrastre un recuadro alrededor del texto. Esc cancela.\n\n"
        "Sobre la traducción:\n"
        "  • Haga clic o pulse Esc para cerrarla\n"
        "  • Mantenga el clic derecho (o pulse Original) para ver el original\n"
        "  • A− / A+ o Ctrl + rueda del ratón cambian el tamaño del texto\n"
        "  • 🔍 Lupa (o M) muestra una lupa; la rueda del ratón acerca o aleja\n"
        "  • Copiar pone la traducción en el portapapeles\n\n"
        "{rk} vuelve a traducir la misma área: útil para juegos, subtítulos y chats.\n\n"
        "El texto se lee en su PC; la traducción necesita Internet.",
        "1. 원문 언어와 번역 언어를 고르세요.\n"
        "2. 어디서든 {hk}를 누르세요(또는 '영역 번역' 클릭).\n"
        "3. 텍스트 주위를 드래그하세요. Esc로 취소합니다.\n\n"
        "번역 위에서:\n"
        "  • 클릭하거나 Esc를 누르면 닫힙니다\n"
        "  • 오른쪽 버튼을 누르고 있으면(또는 '원문') 원문이 보입니다\n"
        "  • A− / A+ 또는 Ctrl + 마우스 휠로 글자 크기 조절\n"
        "  • 🔍 돋보기(또는 M)로 돋보기 표시, 휠로 확대/축소\n"
        "  • '복사'로 번역을 클립보드에 복사\n\n"
        "{rk}는 같은 영역을 다시 번역합니다. 게임, 영상 자막, 채팅에 편리합니다.\n\n"
        "텍스트 인식은 PC에서 이루어지며, 번역에는 인터넷이 필요합니다.",
        "1. 翻訳元と翻訳先の言語を選びます。\n"
        "2. どこでも {hk} を押します（または「範囲を翻訳」をクリック）。\n"
        "3. 文字を囲むようにドラッグします。Esc でキャンセル。\n\n"
        "翻訳の上で：\n"
        "  • クリックまたは Esc で閉じる\n"
        "  • 右クリックを押したまま（または「原文」）で原文を表示\n"
        "  • A− / A+ または Ctrl + マウスホイールで文字サイズを変更\n"
        "  • 🔍 拡大鏡（または M）で拡大鏡を表示、ホイールで拡大縮小\n"
        "  • 「コピー」で翻訳をクリップボードにコピー\n\n"
        "{rk} で同じ範囲をもう一度翻訳できます。ゲーム、動画の字幕、チャットに便利です。\n\n"
        "文字の読み取りは PC 上で行い、翻訳にはインターネットが必要です。"),
    "about.text": (
        "{app} {ver}\n\nMade by {author}\nContact: {contact}\n\n"
        "Text recognition: Tesseract OCR (Apache 2.0)\n"
        "Translation: Google Translate, MyMemory (backup)",
        "{app} {ver}\n\n作者：{author}\n联系方式：{contact}\n\n"
        "文字识别：Tesseract OCR（Apache 2.0）\n翻译：Google 翻译、MyMemory（备用）",
        "{app} {ver}\n\n作者：{author}\n聯絡方式：{contact}\n\n"
        "文字辨識：Tesseract OCR（Apache 2.0）\n翻譯：Google 翻譯、MyMemory（備用）",
        "{app} {ver}\n\nCreado por {author}\nContacto: {contact}\n\n"
        "Reconocimiento de texto: Tesseract OCR (Apache 2.0)\n"
        "Traducción: Google Translate, MyMemory (respaldo)",
        "{app} {ver}\n\n제작: {author}\n연락처: {contact}\n\n"
        "텍스트 인식: Tesseract OCR (Apache 2.0)\n번역: Google 번역, MyMemory(예비)",
        "{app} {ver}\n\n作者：{author}\n連絡先：{contact}\n\n"
        "文字認識：Tesseract OCR（Apache 2.0）\n翻訳：Google 翻訳、MyMemory（予備）"),
    # ------------------------------------------- translation-language names
    "lang.English": ("English", "英语", "英語", "Inglés", "영어", "英語"),
    "lang.Chinese (Simplified)": ("Chinese (Simplified)", "简体中文", "簡體中文",
                                  "Chino (simplificado)", "중국어(간체)",
                                  "中国語（簡体字）"),
    "lang.Chinese (Traditional)": ("Chinese (Traditional)", "繁体中文", "繁體中文",
                                   "Chino (tradicional)", "중국어(번체)",
                                   "中国語（繁体字）"),
    "lang.Spanish": ("Spanish", "西班牙语", "西班牙語", "Español", "스페인어",
                     "スペイン語"),
    "lang.Korean": ("Korean", "韩语", "韓語", "Coreano", "한국어", "韓国語"),
    "lang.Japanese": ("Japanese", "日语", "日語", "Japonés", "일본어", "日本語"),
}

_IDX = {code: i for i, (code, _n) in enumerate(UI_LANGS)}
_current = ["en"]


def set_language(code):
    _current[0] = code if code in _IDX else "en"


def language():
    return _current[0]


def _(key, **fmt):
    row = _S.get(key)
    if row is None:
        text = key
    else:
        text = row[_IDX[_current[0]]] or row[0]
    return text.format(**fmt) if fmt else text


def lang_name(name):
    """Localised display name of a translation language ('Spanish' -> 'Español')."""
    return _("lang." + name)


def detect_language():
    """Best interface language for this computer."""
    import os
    try:
        if os.name == "nt":
            import ctypes
            lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            prim, sub = lid & 0x3FF, lid >> 10
            if prim == 0x04:
                return "zh-TW" if sub in (0x01, 0x03, 0x05) else "zh-CN"
            return {0x0A: "es", 0x12: "ko", 0x11: "ja"}.get(prim, "en")
        import locale
        loc = (locale.getlocale()[0] or os.environ.get("LANG", "")).lower()
        if loc.startswith("zh"):
            return "zh-TW" if ("tw" in loc or "hk" in loc or "hant" in loc) else "zh-CN"
        for p, c in (("es", "es"), ("ko", "ko"), ("ja", "ja")):
            if loc.startswith(p):
                return c
    except Exception:
        pass
    return "en"


def check():
    """Every key has all six languages and the same {placeholders}."""
    import re
    bad = []
    for k, row in _S.items():
        if len(row) != len(UI_LANGS):
            bad.append((k, "count"))
            continue
        ph = set(re.findall(r"{(\w+)}", row[0]))
        for i, t in enumerate(row):
            if not t or set(re.findall(r"{(\w+)}", t)) != ph:
                bad.append((k, UI_LANGS[i][0]))
    return bad
