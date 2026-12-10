<div dir="rtl">

<div align="center">

🌐 [English](README.md) · **فارسی (Persian)**

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo/logo_wordmark_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/logo/logo_wordmark_light.png">
  <img alt="لوگوی تاپ — توجیه طرح اقتصادی" src="docs/images/logo/logo_wordmark_light.png" width="150">
</picture>

# TOP — توجیه اقتصادی پروژه

**نرم‌افزار تحت‌وب امکان‌سنجی و مدل‌سازی مالی پروژه‌ها مطابق متدولوژی UNIDO COMFAR III — کاملاً سمت کاربر با پایتون، Flet و Pyodide WebAssembly**

[![Version](https://img.shields.io/badge/version-1.0.0-1E3A5F?style=flat-square)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?style=flat-square)](pyproject.toml)
[![Flet](https://img.shields.io/badge/UI-Flet%20%2B%20Pyodide%20WASM-02569B?style=flat-square)](https://flet.dev)
[![Methodology](https://img.shields.io/badge/methodology-UNIDO%20COMFAR%20III-0F62FE?style=flat-square)](docs/unido_financial_methodology.md)
[![License](https://img.shields.io/badge/license-MIT-16A34A?style=flat-square)](LICENSE)
[![CI](https://github.com/Arbabpouri/TOP/actions/workflows/ci.yml/badge.svg)](https://github.com/Arbabpouri/TOP/actions/workflows/ci.yml)

[**اجرای آنلاین برنامه**](https://arbabpouri.github.io/TOP/) · [**راهنمای تصویری صفحه به صفحه (فارسی)**](docs/guide/fa/README.md) · [**Visual Guide (English)**](docs/guide/en/README.md) · [**معماری سیستم**](docs/architecture.md) · [**فرمول‌ها و متدولوژی**](docs/unido_financial_methodology.md)

<br>

<img src="docs/images/hero_results_fa.png" alt="نمای نتایج و جداول استاندارد UNIDO در محیط فارسی راست‌به‌چپ TOP" width="900">

</div>

---

## معرفی سامانه

سامانه **TOP (توجیه اقتصادی پروژه)** یک نرم‌افزار تخصصی **کاملاً سمت کاربر (100% Client-Side)** برای تهیه مطالعات امکان‌سنجی فنی–اقتصادی و مدل‌سازی مالی پروژه‌ها بر پایه متدولوژی استاندارد **UNIDO COMFAR III** است.

تمامی محاسبات بدون نیاز به سرور و مستقیماً در مرورگر کاربر با **Python 3.12 + Flet + Pyodide WebAssembly** اجرا می‌شوند:
- **حریم خصوصی کامل:** اطلاعات مالی و مدل‌های شما هرگز از مرورگر خارج نمی‌شوند و به‌صورت محلی در **IndexedDB** ذخیره می‌گردند.
- **نصب به‌صورت PWA آفلاین:** پس از نخستین بارگذاری کامل، **Service Worker** هسته WASM، موتور رندر CanvasKit، آیکون‌ها و فونت‌های `Vazirmatn` را ذخیره می‌کند تا برنامه به‌صورت مستقل و آفلاین قابل اجرا باشد.
- **دقت حسابداری قطعی:** موتور خالص پایتون در پایان هر دوره، تساوی ترازنامه (`|Assets − (Liabilities + Equity)| < 1e-4`) را کنترل و تضمین می‌کند.

<details>
<summary><b>پیش‌نمایش: پوسته تیره (Dark Theme) با تقویم شمسی و راست‌به‌چپ زنده</b></summary>
<br>
<p align="center">
  <img src="docs/images/results_dark_fa.png" alt="پوسته تیره TOP در زبان فارسی و تقویم شمسی" width="860">
</p>
</details>

---

## نسخه آنلاین و دامنه فعلی

- **نسخه آنلاین (GitHub Pages):** <https://arbabpouri.github.io/TOP/>
- **دامنه انتشار فعلی:** در حال حاضر تمرکز پروژه روی **نسخه وب آنلاین و PWA** برای دسترسی سریع بدون نصب است؛ ساخت نصب‌کننده‌های بومی دسکتاپ و موبایل به مراحل بعدی موکول شده و ساختار کد برای هر دو پلتفرم آماده نگه داشته شده است.

---

## قابلیت‌های کلیدی

| بخش | امکانات و ویژگی‌ها |
|---|---|
| **موتور محاسباتی UNIDO** | موتور خالص پایتون (بدون نیاز به SciPy/NumPy) شامل **۱۱ جدول استاندارد مالی + تحلیل اقتصادی (`ENPV`، `EIRR`، `B/C Ratio`)**، مبنای **قیمت ثابت و جاری**، پشتیبانی از **طرح جدید و طرح توسعه (افزایشی)**، و کنترل خودکار ترازنامه در تک‌تک دوره‌ها. |
| **۱۰ ماژول ورودی و ۴ نوع درایور** | تنظیمات پروژه و افق (`C + P`)، ارز و تورم، سرمایه‌گذاری ثابت (`CapEx` با ۶ روش استهلاک)، تولید و فروش، هزینه‌های عملیاتی (`OpEx` با تفکیک ثابت/متغیر)، سرمایه در گردش (روش `MDC`)، تأمین مالی و **دستیار وام (Loan Wizard)**، مالیات و معافیت‌ها (پلکان، دوره معافیت، انتقال زیان، ذخیره قانونی)، نرخ تنزیل و **محاسبه‌گر WACC**، و سناریوها. پشتیبانی از درایورهای **مستقیم**، **تعداد × قیمت واحد**، **درصدی** و **فرمول ۴ عاملی**. |
| **جداول شبه‌اکسل و درخت مدل** | ستون عنوان چسبان، ابزارهای سطر (`پرکردن به راست`، `دوران بهره‌برداری`، `رشد ٪`، `درونیابی`، `ضرب ضریب`، `پاک‌کردن`)، **کپی/چسباندن TSV** مستقیم از اکسل (با پشتیبانی کامل از ارقام فارسی، عربی و لاتین)، `Ctrl+Z` / `Ctrl+Y`، و مدیریت کامل گره‌های درخت تحلیلی. |
| **نمودارها و تحلیل ریسک** | **نمودار عنکبوتی حساسیت** (`٪۳۰-` تا `٪۳۰+` به همراه گره انتخابی)، جدول **مقادیر آستانه (Switching Values)** با روش عددی Brent (`NPV = 0`)، **نقشه حرارتی دوبعدی (`NPV`/`IRR`)**، منحنی **نقطه سر‌به‌سر**، **جریان نقد و بازگشت سرمایه تجمعی**، تفکیک هزینه، **مدیریت سناریوها** (`Base`، `Optimistic`، `Pessimistic`، `High Inflation` و سفارشی) و کپی خروجی برداری **SVG**. |
| **خروجی‌ها و پشتیبان‌گیری** | دانلود مستقیم در مرورگر بدون سرور: **اکسل چندشیته (`.xlsx`)** با چیدمان راست‌به‌چپ (`rightToLeft`) در فارسی، **گزارش جامع HTML5 قابل چاپ به PDF (`.html`)** همراه با نمودارهای SVG، **چکیده مدیریتی PDF (`.pdf`)**، فایل پشتیبان `.cmf.json` و قالب سفارشی `.cmftemplate.json`. |
| **طرح‌های نمونه و قالب‌های بخشی** | **۳ طرح نمونه تراز‌شده** (`demo_industrial`، `demo_tech_saas`، `demo_agriculture`) و **۸ الگوی تخصصی دوزبانه** (`industrial`، `agriculture`، `tech_saas`، `real_estate`، `tourism`، `services_medical`، `energy_infra`، `blank_custom`). |
| **بومی‌سازی کامل و پوسته‌ها** | تغییر زنده زبان **فارسی (RTL) ↔ انگلیسی (LTR)**، تقویم **شمسی (جلالی) ↔ میلادی**، ارقام **فارسی (`۱۲۳`) ↔ لاتین (`123`)**، فونت بسته‌بندی‌شده `Vazirmatn` و پوسته‌های **روشن و تیره**. |

---

## راهنمای تصویری استفاده (صفحه به صفحه)

راهنمای گام‌به‌گام و مصور استفاده از تمامی صفحات سامانه با تصاویر واقعی برنامه (به دو زبان **فارسی** و **انگلیسی**):

| صفحه | موضوع | فارسی | English |
|---|---|---|---|
| **فهرست** | نقشه راهنما و دسترسی سریع به صفحات | [فهرست راهنمای فارسی](docs/guide/fa/README.md) | [Guide Index](docs/guide/en/README.md) |
| **صفحه ۱** | شروع سریع، طرح‌های نمونه، قالب‌های بخشی و نصب PWA | [۰۱ · شروع سریع و قالب‌ها](docs/guide/fa/01-getting-started.md) | [01 · Getting Started](docs/guide/en/01-getting-started.md) |
| **صفحه ۲** | ساختار محیط کاربری، حالت RTL، پوسته‌ها و درخت مدل | [۰۲ · محیط کاربری و بومی‌سازی](docs/guide/fa/02-interface-and-localization.md) | [02 · Interface & RTL](docs/guide/en/02-interface-and-localization.md) |
| **صفحه ۳** | تنظیمات پروژه، افق زمانی (`C+P`)، ظرفیت و چندارزی | [۰۳ · تنظیمات طرح و ارز](docs/guide/fa/03-project-setup-and-currency.md) | [03 · Setup & Currency](docs/guide/en/03-project-setup-and-currency.md) |
| **صفحه ۴** | جداول ورود داده، درایورها، CapEx/OpEx، دستیار وام و مالیات | [۰۴ · ورود داده، وام و مالیات](docs/guide/fa/04-data-input-and-grid.md) | [04 · Data Input & Grid](docs/guide/en/04-data-input-and-grid.md) |
| **صفحه ۵** | اجرای محاسبات، نوار KPI و هر ۱۱+۱ جدول استاندارد UNIDO | [۰۵ · محاسبه، KPI و جداول](docs/guide/fa/05-calculation-and-results.md) | [05 · Results & Schedules](docs/guide/en/05-calculation-and-results.md) |
| **صفحه ۶** | نمودار عنکبوتی، مقادیر آستانه، نقشه حرارتی و سناریوها | [۰۶ · نمودارها و تحلیل ریسک](docs/guide/fa/06-charts-sensitivity-scenarios.md) | [06 · Charts & Risk](docs/guide/en/06-charts-sensitivity-scenarios.md) |
| **صفحه ۷** | خروجی اکسل، گزارش چاپی HTML/PDF، پشتیبان `.cmf.json` و امنیت | [۰۷ · خروجی‌ها و پشتیبان‌گیری](docs/guide/fa/07-exports-and-backups.md) | [07 · Exports & Backups](docs/guide/en/07-exports-and-backups.md) |

> خلاصه تک‌صفحه‌ای نیز در [docs/user_guide_fa.md](docs/user_guide_fa.md) و [docs/user_guide_en.md](docs/user_guide_en.md) در دسترس است.

---

## معماری و فناوری‌ها

پروژه از معماری **Clean Architecture + MVVM** با جداسازی کامل هسته محاسباتی از رابط کاربری پیروی می‌کند:

<div dir="ltr">

```text
ui/ (Flet views, components, dialogs) ──► ui/state/ (AppState, Undo) ──► core/ (100% headless pure Python)
                                                                            ├── domain/     (Pydantic v2 models)
                                                                            ├── math/       (npv, pmt, brentq, irr, mirr)
                                                                            ├── engine/     (11+1 UNIDO pipeline)
                                                                            ├── templates/  (8 sector JSON templates)
                                                                            ├── demo/       (3 verified demo studies)
                                                                            ├── storage/    (IndexedDB, SQLite, Memory)
                                                                            └── export/     (Excel, HTML, PDF, SVG)
```

</div>

- **وابستگی‌های زمان اجرا (سازگار با Pyodide WASM):** `flet`، `pydantic`، `openpyxl`، `fpdf2`، `jdatetime` — بدون استفاده از `scipy`، `numpy`، `pandas`، `matplotlib` یا `weasyprint`.
- **اسناد فنی:** [معماری سیستم](docs/architecture.md) · [متدولوژی UNIDO](docs/unido_financial_methodology.md) · [ذخیره‌سازی مرورگر و Pyodide](docs/browser_storage_and_pyodide.md) · [ساخت قالب سفارشی](docs/custom_templates_guide.md) · [تصمیمات معماری (ADR)](docs/adr/)

---

## شروع سریع برای توسعه‌دهندگان

**پیش‌نیازها:** Python 3.12+، ابزار [`uv`](https://docs.astral.sh/uv/) و Git.

<div dir="ltr">

```bash
# 1. Clone & install dependencies
git clone https://github.com/Arbabpouri/TOP.git && cd TOP
uv sync

# 2. Run quality checks (lint, format, type-check, unit & engine tests)
uv run ruff check .
uv run ruff format --check .
uv run mypy src/core
uv run pytest --cov=src/core --cov-report=term-missing

# 3. Run the web app locally
uv run --with "flet-cli>=0.86,<1.0" --with "flet-web>=0.86,<1.0" flet run --web src/main.py

# 4. Build the self-hosted offline PWA web bundle (output -> build/web)
uv run --with "flet-cli>=0.86,<1.0" --with "flet-web>=0.86,<1.0" python scripts/build_web.py --base-url "/TOP/"
```

</div>

جزئیات بیشتر در [docs/developer_setup.md](docs/developer_setup.md).

---

## نقشه راه پروژه (نسخه 1.0.0)

تمامی ۸ فاز برنامه‌ریزی‌شده با موفقیت تکمیل شده‌اند — برای جزئیات به [phases/README.md](phases/README.md) و [CHANGELOG.md](CHANGELOG.md) مراجعه کنید:

| فاز | خروجی کلیدی | وضعیت |
|---|---|---|
| **۰** | راه‌اندازی اولیه، قوانین حاکمیتی، CI و خط استقرار GitHub Pages | ✅ تکمیل‌شده |
| **۱** | پوسته Flet، تم روشن/تیره، دوزبانه EN/FA راست‌به‌چپ، تقویم شمسی و فونت `Vazirmatn` | ✅ تکمیل‌شده |
| **۲** | مدل‌های دامنه، ۸ قالب تخصصی، ذخیره‌سازی IndexedDB / SQLite | ✅ تکمیل‌شده |
| **۳** | موتور خالص پایتون UNIDO COMFAR III (مالی و اقتصادی) | ✅ تکمیل‌شده |
| **۴** | جداول شبه‌اکسل، Undo/Redo، چسباندن TSV و هر ۱۰ ماژول ورودی | ✅ تکمیل‌شده |
| **۵** | اتصال دکمه محاسبه، نوار KPI و هر ۱۱+۱ جدول خروجی استاندارد | ✅ تکمیل‌شده |
| **۶** | نمودارهای تحلیلی، حساسیت عنکبوتی/آستانه Brent، نقشه حرارتی و سناریوها | ✅ تکمیل‌شده |
| **۷** | خروجی اکسل (`.xlsx`)، گزارش HTML/PDF، دانلود Blob و ۳ طرح نمونه | ✅ تکمیل‌شده |
| **۸** | بسته آفلاین PWA و Pyodide WASM، بهینه‌سازی CI/CD و انتشار **v1.0.0** | ✅ تکمیل‌شده |

---

## ساختار مخزن

<div dir="ltr">

```text
.agents/     AI engineering rules, skills & SOP workflows
assets/      Bundled Vazirmatn fonts, PWA manifest & generated icons
docs/        Architecture, UNIDO formulas, ADRs & illustrated page-by-page user guides
phases/      Phase specifications and completion tracker
scripts/     Web PWA build (build_web.py) & deterministic icon generator
src/         Application source (core/, i18n/, ui/, main.py)
tests/       Automated pytest suite (math, engine, storage, i18n, UI, PWA)
```

</div>

---

## نشان‌های هویت بصری (لوگو)

نسخه‌های سازگار با پوسته روشن و تیره با پس‌زمینه شفاف برای پوسته PWA و مستندات دوزبانه:

| لوگوتایپ فارسی («تاپ · توجیه طرح اقتصادی») | نشانگر اصلی اپلیکیشن (Icon Mark) |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/logo/logo_wordmark_dark.png"><source media="(prefers-color-scheme: light)" srcset="docs/images/logo/logo_wordmark_light.png"><img alt="لوگوتایپ فارسی تاپ" src="docs/images/logo/logo_wordmark_light.png" width="110"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/logo/logo_mark_dark.png"><source media="(prefers-color-scheme: light)" srcset="docs/images/logo/logo_mark_light.png"><img alt="نشانگر اصلی تاپ" src="docs/images/logo/logo_mark_light.png" width="120"></picture> |

---

## مشارکت و مجوز

- جریان برنچ‌ها: `main` ← `develop` ← `<type>/<topic>` با پیام‌های کامیت Conventional Commits — راهنما: [CONTRIBUTING.md](CONTRIBUTING.md).
- منتشرشده تحت مجوز **MIT** — مشاهده [LICENSE](LICENSE).

</div>
