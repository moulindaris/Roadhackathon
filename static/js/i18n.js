/**
 * RoadWatch AI — Multilingual i18n
 * Supports: English (en), Tamil (ta), Hindi (hi), Telugu (te), Kannada (kn)
 */

const RW_TRANSLATIONS = {
  en: {
    // Nav
    nav_report:   "Report Hazard",
    nav_map:      "Live Map",
    nav_roads:    "Road Database",
    nav_dashboard:"Dashboard",
    nav_home:     "Home",

    // Report page
    report_title:       "Report a Road Hazard",
    report_subtitle:    "Your report goes through AI verification and community confirmation before being escalated to the responsible authority.",
    hazard_type:        "Hazard Type",
    severity:           "Severity",
    location:           "Location",
    description:        "Description",
    photo_evidence:     "Photo Evidence",
    submit_report:      "Submit Hazard Report",
    detect_gps:         "Auto-detect GPS",
    voice_report:       "Speak",
    ai_assist:          "AI Complaint Assistant",
    ai_assist_sub:      "Describe the issue — AI drafts the complaint for you.",
    draft_complaint_btn:"Draft Complaint",
    sms_complaint:      "SMS Complaint",
    file_complaint:     "File Complaint",

    // Hazard types
    pothole:            "Pothole",
    speed_breaker:      "Speed Breaker",
    crack:              "Road Crack",
    waterlogging:       "Waterlogging",
    missing_signage:    "Missing Sign",
    other:              "Other",

    // Severity
    high:               "High",
    medium:             "Medium",
    low:                "Low",
    high_desc:          "Immediate danger",
    medium_desc:        "Moderate risk",
    low_desc:           "Minor inconvenience",

    // Status
    pending:            "Pending",
    verified:           "Verified",
    resolved:           "Resolved",

    // Road page
    road_details:       "Road Details",
    budget_transparency:"Budget Transparency",
    contractor:         "Contractor",
    authority:          "Authority",
    last_relaying:      "Last Relaying",
    next_inspection:    "Next Inspection",
    road_quality:       "Road Quality Index",
    budget_sanctioned:  "Sanctioned",
    budget_spent:       "Spent",
    budget_remaining:   "Remaining",

    // Common
    loading:            "Loading…",
    search:             "Search",
    no_results:         "No results found",
    ask_ai:             "Ask AI Assistant",
    show_history:       "Show repair history",
    why_budget:         "Why is the budget high?",
    draft_for_pothole:  "Draft a complaint for pothole",
    offline_mode:       "Offline Mode",
    online_mode:        "Online · Full Quality",
    low_bandwidth:      "Low Bandwidth",
  },

  ta: {
    // Nav
    nav_report:   "ஆபத்து புகாரளி",
    nav_map:      "நேரடி வரைபடம்",
    nav_roads:    "சாலை தரவுத்தளம்",
    nav_dashboard:"டாஷ்போர்ட்",
    nav_home:     "முகப்பு",

    // Report page
    report_title:       "சாலை ஆபத்தை புகாரளிக்கவும்",
    report_subtitle:    "உங்கள் புகார் AI சரிபார்ப்பு மற்றும் சமூக உறுதிப்படுத்தலுக்குப் பிறகு அதிகாரிகளிடம் அனுப்பப்படும்.",
    hazard_type:        "ஆபத்து வகை",
    severity:           "தீவிரம்",
    location:           "இடம்",
    description:        "விவரம்",
    photo_evidence:     "புகைப்பட ஆதாரம்",
    submit_report:      "புகார் சமர்ப்பிக்கவும்",
    detect_gps:         "GPS தானாக கண்டறிதல்",
    voice_report:       "பேசுங்கள்",
    ai_assist:          "AI புகார் உதவியாளர்",
    ai_assist_sub:      "பிரச்சனையை விவரிக்கவும் — AI புகாரை வரைவு செய்யும்.",
    draft_complaint_btn:"புகார் வரைவு",
    sms_complaint:      "SMS புகார்",
    file_complaint:     "புகார் தாக்கல்",

    // Hazard types
    pothole:            "குழி",
    speed_breaker:      "வேக தடை",
    crack:              "சாலை வெடிப்பு",
    waterlogging:       "நீர்தேக்கம்",
    missing_signage:    "காணாமல் போன அடையாளம்",
    other:              "மற்றவை",

    // Severity
    high:               "அதிகம்",
    medium:             "மிதமான",
    low:                "குறைவு",
    high_desc:          "உடனடி ஆபத்து",
    medium_desc:        "மிதமான ஆபத்து",
    low_desc:           "சிறிய இடையூறு",

    // Status
    pending:            "நிலுவையில்",
    verified:           "சரிபார்க்கப்பட்டது",
    resolved:           "தீர்க்கப்பட்டது",

    // Road page
    road_details:       "சாலை விவரங்கள்",
    budget_transparency:"பட்ஜெட் வெளிப்படைத்தன்மை",
    contractor:         "ஒப்பந்தக்காரர்",
    authority:          "அதிகாரம்",
    last_relaying:      "கடைசி போடுதல்",
    next_inspection:    "அடுத்த ஆய்வு",
    road_quality:       "சாலை தர குறியீடு",
    budget_sanctioned:  "ஒதுக்கப்பட்டது",
    budget_spent:       "செலவிடப்பட்டது",
    budget_remaining:   "மீதமுள்ளது",

    // Common
    loading:            "ஏற்றுகிறது…",
    search:             "தேடுக",
    no_results:         "முடிவுகள் இல்லை",
    ask_ai:             "AI உதவியாளரிடம் கேளுங்கள்",
    show_history:       "பழுதுபார்ப்பு வரலாறு",
    why_budget:         "பட்ஜெட் ஏன் அதிகம்?",
    draft_for_pothole:  "குழிக்கான புகார் வரைவு",
    offline_mode:       "ஆஃப்லைன் முறை",
    online_mode:        "ஆன்லைன் · முழு தரம்",
    low_bandwidth:      "குறைந்த அலைவரிசை",
  },

  hi: {
    // Nav
    nav_report:   "खतरा रिपोर्ट करें",
    nav_map:      "लाइव मैप",
    nav_roads:    "सड़क डेटाबेस",
    nav_dashboard:"डैशबोर्ड",
    nav_home:     "होम",

    // Report page
    report_title:       "सड़क खतरे की रिपोर्ट करें",
    report_subtitle:    "आपकी रिपोर्ट AI सत्यापन और सामुदायिक पुष्टि के बाद संबंधित प्राधिकरण को भेजी जाएगी।",
    hazard_type:        "खतरे का प्रकार",
    severity:           "गंभीरता",
    location:           "स्थान",
    description:        "विवरण",
    photo_evidence:     "फोटो प्रमाण",
    submit_report:      "रिपोर्ट जमा करें",
    detect_gps:         "GPS स्वतः-पहचान",
    voice_report:       "बोलें",
    ai_assist:          "AI शिकायत सहायक",
    ai_assist_sub:      "समस्या बताएं — AI शिकायत का मसौदा तैयार करेगा।",
    draft_complaint_btn:"शिकायत का मसौदा",
    sms_complaint:      "SMS शिकायत",
    file_complaint:     "शिकायत दर्ज करें",

    // Hazard types
    pothole:            "गड्ढा",
    speed_breaker:      "स्पीड ब्रेकर",
    crack:              "सड़क दरार",
    waterlogging:       "जलजमाव",
    missing_signage:    "गायब संकेत",
    other:              "अन्य",

    // Severity
    high:               "उच्च",
    medium:             "मध्यम",
    low:                "कम",
    high_desc:          "तत्काल खतरा",
    medium_desc:        "मध्यम जोखिम",
    low_desc:           "मामूली असुविधा",

    // Status
    pending:            "लंबित",
    verified:           "सत्यापित",
    resolved:           "हल किया गया",

    // Road page
    road_details:       "सड़क विवरण",
    budget_transparency:"बजट पारदर्शिता",
    contractor:         "ठेकेदार",
    authority:          "प्राधिकरण",
    last_relaying:      "अंतिम रिलेइंग",
    next_inspection:    "अगला निरीक्षण",
    road_quality:       "सड़क गुणवत्ता सूचकांक",
    budget_sanctioned:  "स्वीकृत",
    budget_spent:       "खर्च",
    budget_remaining:   "शेष",

    // Common
    loading:            "लोड हो रहा है…",
    search:             "खोजें",
    no_results:         "कोई परिणाम नहीं",
    ask_ai:             "AI सहायक से पूछें",
    show_history:       "मरम्मत इतिहास",
    why_budget:         "बजट अधिक क्यों है?",
    draft_for_pothole:  "गड्ढे की शिकायत का मसौदा",
    offline_mode:       "ऑफलाइन मोड",
    online_mode:        "ऑनलाइन · पूर्ण गुणवत्ता",
    low_bandwidth:      "कम बैंडविड्थ",
  },

  te: {
    // Nav
    nav_report:   "ప్రమాదం నివేదించు",
    nav_map:      "లైవ్ మ్యాప్",
    nav_roads:    "రోడ్ డేటాబేస్",
    nav_dashboard:"డాష్‌బోర్డ్",
    nav_home:     "హోమ్",

    // Report page
    report_title:       "రోడ్ ప్రమాదాన్ని నివేదించండి",
    report_subtitle:    "మీ నివేదిక AI ధృవీకరణ మరియు సమాజ నిర్ధారణ తర్వాత సంబంధిత అధికారికి పంపబడుతుంది.",
    hazard_type:        "ప్రమాద రకం",
    severity:           "తీవ్రత",
    location:           "స్థానం",
    description:        "వివరణ",
    photo_evidence:     "ఫోటో ఆధారం",
    submit_report:      "నివేదిక సమర్పించు",
    detect_gps:         "GPS స్వయంచాలక గుర్తింపు",
    voice_report:       "మాట్లాడండి",
    ai_assist:          "AI ఫిర్యాదు సహాయకుడు",
    ai_assist_sub:      "సమస్యను వివరించండి — AI ఫిర్యాదు రూపొందిస్తుంది.",
    draft_complaint_btn:"ఫిర్యాదు రూపకల్పన",
    sms_complaint:      "SMS ఫిర్యాదు",
    file_complaint:     "ఫిర్యాదు నమోదు",

    // Hazard types
    pothole:            "గుంత",
    speed_breaker:      "స్పీడ్ బ్రేకర్",
    crack:              "రోడ్ పగులు",
    waterlogging:       "నీరు నిలకడ",
    missing_signage:    "గుర్తు కనుపించలేదు",
    other:              "ఇతర",

    // Severity
    high:               "అధిక",
    medium:             "మధ్యస్తం",
    low:                "తక్కువ",
    high_desc:          "తక్షణ ప్రమాదం",
    medium_desc:        "మధ్యస్థ ప్రమాదం",
    low_desc:           "స్వల్ప ఇబ్బంది",

    // Status
    pending:            "పెండింగ్",
    verified:           "ధృవీకరించబడింది",
    resolved:           "పరిష్కరించబడింది",

    // Road page
    road_details:       "రోడ్ వివరాలు",
    budget_transparency:"బడ్జెట్ పారదర్శకత",
    contractor:         "కాంట్రాక్టర్",
    authority:          "అధికారం",
    last_relaying:      "చివరి పునర్నిర్మాణం",
    next_inspection:    "తదుపరి తనిఖీ",
    road_quality:       "రోడ్ నాణ్యత సూచిక",
    budget_sanctioned:  "మంజూరైంది",
    budget_spent:       "ఖర్చు చేయబడింది",
    budget_remaining:   "మిగిలింది",

    // Common
    loading:            "లోడ్ అవుతోంది…",
    search:             "వెతకండి",
    no_results:         "ఫలితాలు లేవు",
    ask_ai:             "AI సహాయకుడిని అడగండి",
    show_history:       "మరమ్మత్తు చరిత్ర",
    why_budget:         "బడ్జెట్ ఎందుకు ఎక్కువ?",
    draft_for_pothole:  "గుంత ఫిర్యాదు రూపకల్పన",
    offline_mode:       "ఆఫ్‌లైన్ మోడ్",
    online_mode:        "ఆన్‌లైన్ · పూర్తి నాణ్యత",
    low_bandwidth:      "తక్కువ బ్యాండ్‌విడ్త్",
  },

  kn: {
    // Nav
    nav_report:   "ಅಪಾಯ ವರದಿ",
    nav_map:      "ನೇರ ನಕ್ಷೆ",
    nav_roads:    "ರಸ್ತೆ ಡೇಟಾಬೇಸ್",
    nav_dashboard:"ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
    nav_home:     "ಮನೆ",

    // Report page
    report_title:       "ರಸ್ತೆ ಅಪಾಯ ವರದಿ ಮಾಡಿ",
    report_subtitle:    "ನಿಮ್ಮ ವರದಿಯು AI ಪರಿಶೀಲನೆ ಮತ್ತು ಸಮುದಾಯ ದೃಢೀಕರಣದ ನಂತರ ಸಂಬಂಧಿತ ಪ್ರಾಧಿಕಾರಕ್ಕೆ ಕಳುಹಿಸಲ್ಪಡುತ್ತದೆ.",
    hazard_type:        "ಅಪಾಯದ ವಿಧ",
    severity:           "ತೀವ್ರತೆ",
    location:           "ಸ್ಥಳ",
    description:        "ವಿವರಣೆ",
    photo_evidence:     "ಫೋಟೋ ಸಾಕ್ಷ್ಯ",
    submit_report:      "ವರದಿ ಸಲ್ಲಿಸಿ",
    detect_gps:         "GPS ಸ್ವಯಂ-ಗುರುತಿಸುವಿಕೆ",
    voice_report:       "ಮಾತನಾಡಿ",
    ai_assist:          "AI ದೂರು ಸಹಾಯಕ",
    ai_assist_sub:      "ಸಮಸ್ಯೆಯನ್ನು ವಿವರಿಸಿ — AI ದೂರನ್ನು ರಚಿಸುತ್ತದೆ.",
    draft_complaint_btn:"ದೂರು ಮಾದರಿ",
    sms_complaint:      "SMS ದೂರು",
    file_complaint:     "ದೂರು ದಾಖಲಿಸಿ",

    // Hazard types
    pothole:            "ಹಳ್ಳ",
    speed_breaker:      "ಸ್ಪೀಡ್ ಬ್ರೇಕರ್",
    crack:              "ರಸ್ತೆ ಬಿರುಕು",
    waterlogging:       "ನೀರು ನಿಲ್ಲುವಿಕೆ",
    missing_signage:    "ಚಿಹ್ನೆ ಕಾಣೆ",
    other:              "ಇತರೆ",

    // Severity
    high:               "ಹೆಚ್ಚು",
    medium:             "ಮಧ್ಯಮ",
    low:                "ಕಡಿಮೆ",
    high_desc:          "ತಕ್ಷಣದ ಅಪಾಯ",
    medium_desc:        "ಮಧ್ಯಮ ಅಪಾಯ",
    low_desc:           "ಸ್ವಲ್ಪ ತೊಂದರೆ",

    // Status
    pending:            "ಬಾಕಿ",
    verified:           "ಪರಿಶೀಲಿಸಲಾಗಿದೆ",
    resolved:           "ಪರಿಹರಿಸಲಾಗಿದೆ",

    // Road page
    road_details:       "ರಸ್ತೆ ವಿವರಗಳು",
    budget_transparency:"ಬಜೆಟ್ ಪಾರದರ್ಶಕತೆ",
    contractor:         "ಗುತ್ತಿಗೆದಾರ",
    authority:          "ಪ್ರಾಧಿಕಾರ",
    last_relaying:      "ಕೊನೆಯ ರಿಲೇಯಿಂಗ್",
    next_inspection:    "ಮುಂದಿನ ತಪಾಸಣೆ",
    road_quality:       "ರಸ್ತೆ ಗುಣಮಟ್ಟ ಸೂಚ್ಯಂಕ",
    budget_sanctioned:  "ಮಂಜೂರು",
    budget_spent:       "ಖರ್ಚು",
    budget_remaining:   "ಉಳಿದಿದೆ",

    // Common
    loading:            "ಲೋಡ್ ಆಗುತ್ತಿದೆ…",
    search:             "ಹುಡುಕಿ",
    no_results:         "ಫಲಿತಾಂಶಗಳಿಲ್ಲ",
    ask_ai:             "AI ಸಹಾಯಕರನ್ನು ಕೇಳಿ",
    show_history:       "ದುರಸ್ತಿ ಇತಿಹಾಸ",
    why_budget:         "ಬಜೆಟ್ ಹೆಚ್ಚು ಏಕೆ?",
    draft_for_pothole:  "ಹಳ್ಳ ದೂರು ಮಾದರಿ",
    offline_mode:       "ಆಫ್‌ಲೈನ್ ಮೋಡ್",
    online_mode:        "ಆನ್‌ಲೈನ್ · ಪೂರ್ಣ ಗುಣಮಟ್ಟ",
    low_bandwidth:      "ಕಡಿಮೆ ಬ್ಯಾಂಡ್‌ವಿಡ್ತ್",
  },
};

const LANG_META = {
  en: { label: 'EN',        native: 'English',  flag: '🇬🇧' },
  ta: { label: 'தமிழ்',    native: 'Tamil',    flag: '🇮🇳' },
  hi: { label: 'हिंदी',   native: 'Hindi',    flag: '🇮🇳' },
  te: { label: 'తెలుగు',  native: 'Telugu',   flag: '🇮🇳' },
  kn: { label: 'ಕನ್ನಡ',   native: 'Kannada',  flag: '🇮🇳' },
};

let _currentLang = 'en';

/** Translate a single key */
function t(key) {
  const dict = RW_TRANSLATIONS[_currentLang] || RW_TRANSLATIONS.en;
  return dict[key] || RW_TRANSLATIONS.en[key] || key;
}

/** Apply translations to all [data-i18n] elements on the page */
function applyLanguage(lang) {
  if (!RW_TRANSLATIONS[lang]) lang = 'en';
  _currentLang = lang;
  localStorage.setItem('rw_lang', lang);

  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    const val = t(key);
    if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
      el.placeholder = val;
    } else if (el.hasAttribute('data-i18n-title')) {
      el.title = val;
    } else {
      el.textContent = val;
    }
  });

  // Update lang switcher button label
  const btn = document.getElementById('lang-btn-label');
  if (btn) btn.textContent = LANG_META[lang]?.label || 'EN';

  // Announce for screen readers
  const live = document.getElementById('a11y-live');
  if (live) live.textContent = `Language changed to ${LANG_META[lang]?.native || lang}`;

  document.documentElement.lang = lang;
}

/** Restore saved language on page load */
function initLanguage() {
  const saved = localStorage.getItem('rw_lang') || 'en';
  applyLanguage(saved);
}

// ── Low Bandwidth Mode ────────────────────────────────────────────────────────

let _lowBandwidth = false;

function initLowBandwidth() {
  const saved = localStorage.getItem('rw_low_bandwidth') === '1';
  // Auto-detect via Network Information API
  const conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  const autoDetect = conn && (conn.effectiveType === 'slow-2g' || conn.effectiveType === '2g' || conn.saveData);
  _lowBandwidth = saved || autoDetect;
  if (_lowBandwidth) _applyLowBandwidth(true);
  _updateLowBandwidthBtn();
}

function toggleLowBandwidth() {
  _lowBandwidth = !_lowBandwidth;
  localStorage.setItem('rw_low_bandwidth', _lowBandwidth ? '1' : '0');
  _applyLowBandwidth(_lowBandwidth);
  _updateLowBandwidthBtn();
  if (window.showToast) {
    showToast(_lowBandwidth ? 'Low bandwidth mode ON — animations disabled' : 'Low bandwidth mode OFF', 'info');
  }
}

function _applyLowBandwidth(enabled) {
  document.body.classList.toggle('low-bandwidth', enabled);
}

function _updateLowBandwidthBtn() {
  const btn = document.getElementById('low-bw-btn');
  if (!btn) return;
  btn.style.color       = _lowBandwidth ? '#F59E0B' : 'rgba(255,255,255,0.4)';
  btn.style.borderColor = _lowBandwidth ? 'rgba(245,158,11,0.4)' : 'rgba(255,255,255,0.1)';
  btn.title             = _lowBandwidth ? 'Low Bandwidth ON — click to disable' : 'Enable Low Bandwidth Mode';
}

// ── Voice Navigation Commands ─────────────────────────────────────────────────

const VOICE_NAV_COMMANDS = {
  en: {
    'open map':       '/map',
    'go to map':      '/map',
    'report':         '/report',
    'file complaint': '/report',
    'open report':    '/report',
    'home':           '/',
    'roads':          '/roads',
    'road database':  '/roads',
    'dashboard':      '/dashboard',
    'governance':     '/governance',
    'data sources':   '/data-sources',
    'leaderboard':    '/leaderboard',
  },
  ta: {
    'வரைபடம்':          '/map',
    'புகாரளி':          '/report',
    'முகப்பு':          '/',
    'சாலை':            '/roads',
    'டாஷ்போர்ட்':      '/dashboard',
  },
  hi: {
    'मैप':              '/map',
    'रिपोर्ट':          '/report',
    'होम':              '/',
    'सड़क':             '/roads',
    'डैशबोर्ड':        '/dashboard',
  },
  te: {
    'మ్యాప్':           '/map',
    'నివేదన':           '/report',
    'హోమ్':            '/',
    'రోడ్':             '/roads',
  },
  kn: {
    'ನಕ್ಷೆ':            '/map',
    'ವರದಿ':             '/report',
    'ಮನೆ':             '/',
    'ರಸ್ತೆ':            '/roads',
  },
};

let _voiceNavRecognition = null;
let _voiceNavActive      = false;

function startVoiceNav() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    if (window.showToast) showToast('Voice not supported in this browser (use Chrome)', 'error');
    return;
  }
  if (_voiceNavActive) { stopVoiceNav(); return; }

  _voiceNavRecognition = new SR();
  _voiceNavRecognition.lang = _currentLang === 'en' ? 'en-IN' :
                               _currentLang === 'ta' ? 'ta-IN' :
                               _currentLang === 'hi' ? 'hi-IN' :
                               _currentLang === 'te' ? 'te-IN' : 'kn-IN';
  _voiceNavRecognition.interimResults = false;
  _voiceNavRecognition.maxAlternatives = 3;

  _voiceNavActive = true;
  _updateVoiceNavBtn(true);

  _voiceNavRecognition.onresult = e => {
    const heard = Array.from(e.results[0]).map(r => r.transcript.toLowerCase().trim());
    const cmds  = { ...VOICE_NAV_COMMANDS.en, ...(VOICE_NAV_COMMANDS[_currentLang] || {}) };
    let matched = null;
    for (const transcript of heard) {
      for (const [cmd, url] of Object.entries(cmds)) {
        if (transcript.includes(cmd)) { matched = url; break; }
      }
      if (matched) break;
    }
    stopVoiceNav();
    if (matched) {
      if (window.showToast) showToast(`Navigating: ${matched}`, 'success');
      setTimeout(() => window.location.href = matched, 600);
    } else {
      if (window.showToast) showToast(`Command not recognised: "${heard[0]}"`, 'error');
    }
  };

  _voiceNavRecognition.onerror = () => stopVoiceNav();
  _voiceNavRecognition.onend   = () => { _voiceNavActive = false; _updateVoiceNavBtn(false); };
  _voiceNavRecognition.start();

  if (window.showToast) showToast('Listening… say "map", "report", "roads", "home"…', 'info');
}

function stopVoiceNav() {
  _voiceNavActive = false;
  _updateVoiceNavBtn(false);
  try { _voiceNavRecognition?.stop(); } catch (_) {}
}

function _updateVoiceNavBtn(active) {
  const btn = document.getElementById('voice-nav-btn');
  if (!btn) return;
  btn.style.color       = active ? '#EF4444' : 'rgba(255,255,255,0.4)';
  btn.style.borderColor = active ? 'rgba(239,68,68,0.4)' : 'rgba(255,255,255,0.1)';
  btn.title             = active ? 'Listening… click to stop' : 'Voice Navigation';
  const icon = btn.querySelector('i');
  if (icon) {
    icon.className = active ? 'fa-solid fa-microphone-slash' : 'fa-solid fa-microphone';
    if (active) icon.classList.add('animate-pulse');
    else        icon.classList.remove('animate-pulse');
  }
}

// ── SMS Complaint Generator ────────────────────────────────────────────────────

function generateSMSText(params) {
  const { hazard_type, severity, location, road_id, road_name, road_type, city } = params;
  const lines = [
    'ROADWATCH COMPLAINT',
    `TYPE: ${(hazard_type || 'POTHOLE').toUpperCase().replace('_',' ')}`,
    `SEVERITY: ${(severity || 'MEDIUM').toUpperCase()}`,
  ];
  if (location)  lines.push(`LOCATION: ${location}`);
  if (road_name) lines.push(`ROAD: ${road_name}`);
  if (road_id)   lines.push(`ROAD ID: ${road_id}`);
  if (city)      lines.push(`CITY: ${city}`);
  lines.push(`DATE: ${new Date().toLocaleDateString('en-IN')}`);
  lines.push('SOURCE: RoadWatch AI');
  return lines.join('\n');
}

function getSMSTarget(road_type, country) {
  if (!country || country === 'India') {
    if (road_type === 'NH')      return { number: '1033', authority: 'NHAI' };
    if (road_type === 'Village') return { number: '14567', authority: 'Gram Panchayat DISHA' };
    return { number: '1913', authority: 'Municipal Helpline' };
  }
  if (country === 'USA')       return { number: '311', authority: 'City Services' };
  if (country === 'UK')        return { number: '80018', authority: 'FixMyStreet SMS' };
  if (country === 'Australia') return { number: '132701', authority: 'Roads Authority' };
  return { number: '1913', authority: 'Helpline' };
}

function openSMSPanel(params) {
  const text   = generateSMSText(params);
  const target = getSMSTarget(params.road_type, params.country || window.RW_COUNTRY || 'India');
  const smsUrl = `sms:${target.number}?body=${encodeURIComponent(text)}`;
  const isMobile = /Mobi|Android/i.test(navigator.userAgent);

  // Remove existing panel
  document.getElementById('sms-panel-overlay')?.remove();

  const overlay = document.createElement('div');
  overlay.id = 'sms-panel-overlay';
  overlay.style.cssText = 'position:fixed;inset:0;z-index:9999;background:rgba(0,0,0,0.7);backdrop-filter:blur(8px);display:flex;align-items:center;justify-content:center;padding:16px';
  overlay.innerHTML = `
    <div style="width:100%;max-width:440px;background:#0D0E1A;border:1px solid rgba(16,185,129,0.3);border-radius:20px;overflow:hidden">
      <!-- Header -->
      <div style="padding:16px 20px;border-bottom:1px solid rgba(255,255,255,0.06);display:flex;align-items:center;gap:12px;background:rgba(16,185,129,0.06)">
        <div style="width:38px;height:38px;border-radius:12px;background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.25);display:flex;align-items:center;justify-content:center">
          <i class="fa-solid fa-comment-sms" style="color:#10B981;font-size:14px"></i>
        </div>
        <div>
          <div style="font-weight:700;color:#fff;font-size:15px">SMS Complaint</div>
          <div style="color:rgba(255,255,255,0.35);font-size:11px">No internet required · Works on 2G / voice network</div>
        </div>
        <button onclick="document.getElementById('sms-panel-overlay').remove()"
                style="margin-left:auto;background:none;border:none;color:rgba(255,255,255,0.35);cursor:pointer;font-size:18px">✕</button>
      </div>
      <!-- Target -->
      <div style="padding:14px 20px;border-bottom:1px solid rgba(255,255,255,0.05);display:flex;gap:12px;align-items:center">
        <div style="flex:1">
          <div style="color:rgba(255,255,255,0.3);font-size:10px;font-family:monospace;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:2px">Send SMS to</div>
          <div style="color:#10B981;font-weight:700;font-size:22px;font-family:monospace">${target.number}</div>
          <div style="color:rgba(255,255,255,0.4);font-size:12px">${target.authority}</div>
        </div>
        ${isMobile
          ? `<a href="${smsUrl}" style="display:flex;align-items:center;gap:8px;padding:10px 18px;border-radius:12px;background:linear-gradient(135deg,#10B981,#059669);color:#fff;font-weight:700;font-size:13px;text-decoration:none">
               <i class="fa-solid fa-paper-plane"></i>Open SMS App
             </a>`
          : `<button onclick="copyToClipboard('${target.number}')"
                    style="display:flex;align-items:center;gap:8px;padding:10px 16px;border-radius:12px;background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.3);color:#10B981;font-weight:700;font-size:12px;cursor:pointer">
               <i class="fa-solid fa-copy"></i>Copy Number
             </button>`
        }
      </div>
      <!-- SMS preview -->
      <div style="padding:16px 20px">
        <div style="color:rgba(255,255,255,0.3);font-size:10px;font-family:monospace;text-transform:uppercase;margin-bottom:8px">Message Preview</div>
        <pre id="sms-preview-text" style="background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.07);border-radius:10px;padding:12px;color:rgba(255,255,255,0.7);font-size:11px;line-height:1.7;white-space:pre-wrap;font-family:monospace">${text}</pre>
        <div style="display:flex;gap:8px;margin-top:12px">
          <button onclick="copySMSText()"
                  style="flex:1;padding:10px;border-radius:12px;background:rgba(0,212,255,0.08);border:1px solid rgba(0,212,255,0.25);color:#00D4FF;font-weight:600;font-size:13px;cursor:pointer">
            <i class="fa-solid fa-copy mr-2"></i>Copy Message
          </button>
          ${isMobile
            ? `<a href="${smsUrl}" style="flex:1;display:flex;align-items:center;justify-content:center;gap:8px;padding:10px;border-radius:12px;background:linear-gradient(135deg,rgba(16,185,129,0.15),rgba(16,185,129,0.08));border:1px solid rgba(16,185,129,0.3);color:#10B981;font-weight:600;font-size:13px;text-decoration:none">
                 <i class="fa-solid fa-comment-sms"></i>Send via SMS
               </a>`
            : ''
          }
        </div>
        <p style="color:rgba(255,255,255,0.2);font-size:10px;margin-top:8px;text-align:center">
          💡 No internet needed — works on any phone network
        </p>
      </div>
    </div>`;

  overlay.addEventListener('click', e => { if (e.target === overlay) overlay.remove(); });
  document.body.appendChild(overlay);
}

function copySMSText() {
  const text = document.getElementById('sms-preview-text')?.textContent || '';
  navigator.clipboard?.writeText(text).then(() => {
    if (window.showToast) showToast('SMS message copied to clipboard', 'success');
  }).catch(() => {
    // Fallback
    const ta = document.createElement('textarea');
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    ta.remove();
    if (window.showToast) showToast('Copied!', 'success');
  });
}

function copyToClipboard(text) {
  navigator.clipboard?.writeText(text).catch(() => {});
  if (window.showToast) showToast(`Copied: ${text}`, 'success');
}

// Init on page load
document.addEventListener('DOMContentLoaded', () => {
  initLanguage();
  initLowBandwidth();
});
