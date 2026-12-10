"""Three realistic, balance-verified demo studies for Phase 7 & public exploration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from core.domain import (
    BilingualText,
    CapExItem,
    CurrencyConfig,
    DirectDriver,
    DiscountingConfig,
    EquityContribution,
    FinancingConfig,
    Horizon,
    LoanFacility,
    OpExItem,
    PercentageDriver,
    Project,
    RevenueItem,
    ScenarioConfig,
    SecondaryCurrency,
    TaxConfig,
    TreeNode,
    UnitDriver,
    WorkingCapitalConfig,
    WorkingCapitalItem,
)


@dataclass(frozen=True, slots=True)
class DemoProjectSpec:
    """Metadata descriptor and factory for a built-in verified demo study."""

    id: str
    title: BilingualText
    subtitle: BilingualText
    sector_id: str
    factory: Callable[[], Project]


def build_industrial_demo() -> Project:
    """Precision Auto-Parts Machining Plant (2C + 10P, multi-loan, replacement cycle)."""
    land_drv = DirectDriver(values={1: 420_000.0})
    civil_drv = DirectDriver(values={1: 700_000.0, 2: 350_000.0})
    mach_drv = DirectDriver(values={1: 950_000.0, 2: 1_450_000.0})
    pre_drv = DirectDriver(values={1: 120_000.0, 2: 80_000.0})

    oem_qty = {p: 18_000.0 + (p - 3) * 600.0 for p in range(3, 13)}
    oem_drv = UnitDriver(
        unit_label=BilingualText(en="pcs", fa="قطعه"),
        quantities=oem_qty,
        unit_price=165.0,
        price_escalation=0.02,
    )
    spare_qty = {p: 6_500.0 + (p - 3) * 250.0 for p in range(3, 13)}
    spare_drv = UnitDriver(
        unit_label=BilingualText(en="kits", fa="کیت"),
        quantities=spare_qty,
        unit_price=95.0,
        price_escalation=0.02,
    )

    mat_drv = PercentageDriver(base_ref="revenue.total", ratio=0.42)
    util_drv = DirectDriver(values={p: 195_000.0 for p in range(3, 13)})
    labor_drv = DirectDriver(values={p: 380_000.0 for p in range(3, 13)})
    maint_drv = PercentageDriver(base_ref="machinery", ratio=0.04)

    return Project(
        name=BilingualText(
            en="Demo: Precision Auto-Parts Plant",
            fa="دمو: کارخانه قطعات دقیق خودرو",
        ),
        description=BilingualText(
            en="UNIDO benchmark industrial manufacturing study with CNC line & replacement cycle.",
            fa="مطالعه امکان‌سنجی صنعتی تولید قطعات خودرو با خط CNC و چرخه جایگزینی.",
        ),
        sector_id="industrial",
        unit_scale="thousands",
        horizon=Horizon(
            construction_periods=2,
            production_periods=10,
            start_year=2026,
            capacity_utilization=[0.65, 0.85, 0.95, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
        ),
        currency=CurrencyConfig(
            reference_currency="USD",
            price_basis="constant",
            default_escalation_rate=0.025,
            secondary_currencies=[SecondaryCurrency(code="EUR", rate_to_reference=1.10)],
        ),
        capex=[
            CapExItem(
                id="land",
                label=BilingualText(en="Industrial Land", fa="زمین صنعتی"),
                category="land",
                driver=land_drv,
                depreciation_method="none",
                useful_life=50,
                shadow_factor=0.95,
            ),
            CapExItem(
                id="civil",
                label=BilingualText(en="Factory Civil Works", fa="ساختمان و سوله صنعتی"),
                category="civil_works",
                driver=civil_drv,
                depreciation_method="straight_line",
                useful_life=20,
                salvage_value_pct=0.10,
            ),
            CapExItem(
                id="machinery",
                label=BilingualText(en="CNC Machining Line", fa="خط ماشین‌آلات CNC"),
                category="machinery_equipment",
                driver=mach_drv,
                depreciation_method="straight_line",
                useful_life=8,
                salvage_value_pct=0.08,
                replacement_cycle=8,
            ),
            CapExItem(
                id="pre_prod",
                label=BilingualText(
                    en="Pre-Production & Licensing",
                    fa="هزینه‌های قبل از بهره‌برداری",
                ),
                category="pre_production",
                driver=pre_drv,
                depreciation_method="straight_line",
                useful_life=5,
            ),
        ],
        revenues=[
            RevenueItem(
                id="rev_oem",
                label=BilingualText(en="OEM Precision Assemblies", fa="مجموعه‌های اصلی OEM"),
                driver=oem_drv,
                shadow_factor=1.05,
            ),
            RevenueItem(
                id="rev_spare",
                label=BilingualText(en="Aftermarket Spare Kits", fa="کیت‌های یدکی بازار"),
                driver=spare_drv,
                shadow_factor=1.0,
            ),
        ],
        opex=[
            OpExItem(
                id="opex_materials",
                label=BilingualText(en="Alloy Steel & Components", fa="فولاد آلیاژی و قطعات"),
                category="raw_materials",
                driver=mat_drv,
                variable_share=0.92,
            ),
            OpExItem(
                id="opex_utilities",
                label=BilingualText(en="Power & Industrial Utilities", fa="برق و انرژی صنعتی"),
                category="utilities",
                driver=util_drv,
                variable_share=0.70,
            ),
            OpExItem(
                id="opex_labor",
                label=BilingualText(en="Direct & Plant Staff", fa="نیروی انسانی مستقیم و کارخانه"),
                category="labor",
                driver=labor_drv,
                variable_share=0.25,
                shadow_factor=0.85,
            ),
            OpExItem(
                id="opex_maint",
                label=BilingualText(en="Preventive Maintenance", fa="تعمیر و نگهداری"),
                category="maintenance",
                driver=maint_drv,
                variable_share=0.35,
            ),
        ],
        working_capital=WorkingCapitalConfig(
            recover_at_horizon_end=True,
            items=[
                WorkingCapitalItem(
                    id="wc_ar",
                    label=BilingualText(en="Accounts Receivable", fa="حساب‌های دریافتنی"),
                    side="asset",
                    mdc=35.0,
                    base_flow="sales_revenue",
                ),
                WorkingCapitalItem(
                    id="wc_inv",
                    label=BilingualText(en="Raw Material Inventory", fa="موجودی مواد اولیه"),
                    side="asset",
                    mdc=40.0,
                    base_flow="raw_materials",
                ),
                WorkingCapitalItem(
                    id="wc_ap",
                    label=BilingualText(en="Accounts Payable", fa="حساب‌های پرداختنی"),
                    side="liability",
                    mdc=30.0,
                    base_flow="raw_materials",
                ),
            ],
        ),
        financing=FinancingConfig(
            equity=EquityContribution(
                initial_cash=200_000.0,
                contributions_by_period={1: 1_100_000.0, 2: 950_000.0},
            ),
            loans=[
                LoanFacility(
                    id="loan_senior",
                    label=BilingualText(en="Industrial Development Loan", fa="تسهیلات توسعه صنعتی"),
                    currency="USD",
                    principal=2_200_000.0,
                    disbursement_by_period={1: 950_000.0, 2: 1_250_000.0},
                    interest_rate=0.09,
                    upfront_fee_rate=0.01,
                    commitment_fee_rate=0.005,
                    grace_periods=1,
                    repayment_periods=7,
                    repayment_type="annuity",
                    idc_mode="capitalize",
                )
            ],
            overdraft_interest_rate=0.14,
            minimum_cash_balance=75_000.0,
        ),
        tax=TaxConfig(
            corporate_tax_rate=0.25,
            tax_holiday_periods=1,
            loss_carry_forward_periods=5,
            legal_reserve_rate=0.05,
            legal_reserve_cap_ratio=0.10,
            dividend_payout_ratio=0.40,
        ),
        discounting=DiscountingConfig(
            discount_rate_total_inv=0.12,
            discount_rate_equity=0.15,
            economic_discount_rate=0.10,
        ),
        scenarios=[
            ScenarioConfig(id="base", name=BilingualText(en="Base Case", fa="سناریوی پایه")),
            ScenarioConfig(
                id="optimistic",
                name=BilingualText(en="Optimistic", fa="خوش‌بینانه"),
                price_multiplier=1.12,
                volume_multiplier=1.08,
                opex_multiplier=0.95,
            ),
            ScenarioConfig(
                id="pessimistic",
                name=BilingualText(en="Pessimistic", fa="بدبینانه"),
                price_multiplier=0.88,
                volume_multiplier=0.90,
                capex_multiplier=1.12,
            ),
        ],
        tree=[
            TreeNode(
                id="grp_capex",
                label=BilingualText(en="Fixed Investment", fa="سرمایه‌گذاری ثابت"),
                group="capex",
                children=[
                    TreeNode(
                        id="land",
                        label=BilingualText(en="Industrial Land", fa="زمین صنعتی"),
                        group="capex",
                        driver=land_drv,
                    ),
                    TreeNode(
                        id="civil",
                        label=BilingualText(en="Factory Civil Works", fa="ساختمان و سوله صنعتی"),
                        group="capex",
                        driver=civil_drv,
                    ),
                    TreeNode(
                        id="machinery",
                        label=BilingualText(en="CNC Machining Line", fa="خط ماشین‌آلات CNC"),
                        group="capex",
                        driver=mach_drv,
                    ),
                    TreeNode(
                        id="pre_prod",
                        label=BilingualText(
                            en="Pre-Production & Licensing",
                            fa="هزینه‌های قبل از بهره‌برداری",
                        ),
                        group="capex",
                        driver=pre_drv,
                    ),
                ],
            ),
            TreeNode(
                id="grp_rev",
                label=BilingualText(en="Sales & Revenues", fa="فروش و درآمد"),
                group="revenue",
                children=[
                    TreeNode(
                        id="rev_oem",
                        label=BilingualText(en="OEM Precision Assemblies", fa="مجموعه‌های اصلی OEM"),
                        group="revenue",
                        driver=oem_drv,
                    ),
                    TreeNode(
                        id="rev_spare",
                        label=BilingualText(en="Aftermarket Spare Kits", fa="کیت‌های یدکی بازار"),
                        group="revenue",
                        driver=spare_drv,
                    ),
                ],
            ),
            TreeNode(
                id="grp_opex",
                label=BilingualText(en="Operating Costs", fa="هزینه‌های عملیاتی"),
                group="opex",
                children=[
                    TreeNode(
                        id="opex_materials",
                        label=BilingualText(
                            en="Alloy Steel & Components",
                            fa="فولاد آلیاژی و قطعات",
                        ),
                        group="opex",
                        driver=mat_drv,
                    ),
                    TreeNode(
                        id="opex_utilities",
                        label=BilingualText(
                            en="Power & Industrial Utilities",
                            fa="برق و انرژی صنعتی",
                        ),
                        group="opex",
                        driver=util_drv,
                    ),
                    TreeNode(
                        id="opex_labor",
                        label=BilingualText(
                            en="Direct & Plant Staff",
                            fa="نیروی انسانی مستقیم و کارخانه",
                        ),
                        group="opex",
                        driver=labor_drv,
                    ),
                    TreeNode(
                        id="opex_maint",
                        label=BilingualText(en="Preventive Maintenance", fa="تعمیر و نگهداری"),
                        group="opex",
                        driver=maint_drv,
                    ),
                ],
            ),
        ],
    )


def build_tech_saas_demo() -> Project:
    """Enterprise B2B Cloud SaaS Platform (1C + 6P, asset-light, ICT tax holiday)."""
    rnd_drv = DirectDriver(values={1: 480_000.0})
    infra_drv = DirectDriver(values={1: 160_000.0, 4: 120_000.0})

    subs_drv = UnitDriver(
        unit_label=BilingualText(en="tenants/yr", fa="مشتری/سال"),
        quantities={2: 180.0, 3: 320.0, 4: 480.0, 5: 620.0, 6: 740.0, 7: 840.0},
        unit_price=3_200.0,
        price_escalation=0.03,
    )
    onboard_drv = DirectDriver(
        values={2: 110_000.0, 3: 150_000.0, 4: 180_000.0, 5: 190_000.0, 6: 190_000.0, 7: 190_000.0}
    )

    cloud_drv = PercentageDriver(base_ref="revenue.total", ratio=0.18)
    eng_drv = DirectDriver(
        values={2: 290_000.0, 3: 340_000.0, 4: 390_000.0, 5: 430_000.0, 6: 460_000.0, 7: 490_000.0}
    )
    gtm_drv = PercentageDriver(base_ref="revenue.total", ratio=0.22)

    return Project(
        name=BilingualText(
            en="Demo: B2B Cloud SaaS Platform",
            fa="دمو: پلتفرم نرم‌افزاری ابری B2B",
        ),
        description=BilingualText(
            en="SaaS platform with recurring tenant subscriptions & ICT tax incentives.",
            fa="پلتفرم اشتراکی سازمانی با رشد پلکانی کاربران و معافیت مالیاتی فناوری اطلاعات.",
        ),
        sector_id="tech_saas",
        unit_scale="thousands",
        horizon=Horizon(
            construction_periods=1,
            production_periods=6,
            start_year=2026,
            capacity_utilization=[1.0] * 6,
        ),
        currency=CurrencyConfig(
            reference_currency="USD",
            price_basis="current",
            default_escalation_rate=0.03,
        ),
        capex=[
            CapExItem(
                id="platform_ip",
                label=BilingualText(en="Core Software & R&D IP", fa="توسعه هسته نرم‌افزار و IP"),
                category="intangibles",
                driver=rnd_drv,
                depreciation_method="straight_line",
                useful_life=5,
            ),
            CapExItem(
                id="cloud_hw",
                label=BilingualText(en="Edge & Compute Hardware", fa="تجهیزات پردازشی و شبکه"),
                category="machinery_equipment",
                driver=infra_drv,
                depreciation_method="ddb_to_sl",
                useful_life=4,
            ),
        ],
        revenues=[
            RevenueItem(
                id="saas_arr",
                label=BilingualText(en="Annual SaaS Subscriptions", fa="اشتراک سالانه پلتفرم"),
                driver=subs_drv,
                shadow_factor=1.10,
            ),
            RevenueItem(
                id="enterprise_setup",
                label=BilingualText(en="Enterprise Onboarding Fees", fa="استقرار و سفارشی‌سازی"),
                driver=onboard_drv,
            ),
        ],
        opex=[
            OpExItem(
                id="opex_cloud",
                label=BilingualText(
                    en="Cloud Hosting & API Costs",
                    fa="میزبانی ابری و سرویس‌ها",  # noqa: RUF001
                ),
                category="utilities",
                driver=cloud_drv,
                variable_share=0.85,
            ),
            OpExItem(
                id="opex_eng",
                label=BilingualText(en="Engineering & Support Team", fa="تیم مهندسی و پشتیبانی"),
                category="labor",
                driver=eng_drv,
                variable_share=0.15,
            ),
            OpExItem(
                id="opex_gtm",
                label=BilingualText(en="Sales & Customer Success", fa="فروش و بازاریابی"),
                category="marketing",
                driver=gtm_drv,
                variable_share=0.60,
            ),
        ],
        working_capital=WorkingCapitalConfig(
            recover_at_horizon_end=True,
            items=[
                WorkingCapitalItem(
                    id="wc_ar",
                    label=BilingualText(en="Enterprise Receivables", fa="مطالبات سازمانی"),
                    side="asset",
                    mdc=30.0,
                    base_flow="sales_revenue",
                ),
                WorkingCapitalItem(
                    id="wc_ap",
                    label=BilingualText(en="Cloud Payables", fa="بدهی‌های ابری"),
                    side="liability",
                    mdc=20.0,
                    base_flow="operating_costs",
                ),
            ],
        ),
        financing=FinancingConfig(
            equity=EquityContribution(
                initial_cash=120_000.0, contributions_by_period={1: 450_000.0}
            ),
            loans=[
                LoanFacility(
                    id="loan_vc_debt",
                    label=BilingualText(en="Venture Debt Facility", fa="تسهیلات رشد فناوری"),
                    currency="USD",
                    principal=250_000.0,
                    disbursement_by_period={1: 250_000.0},
                    interest_rate=0.11,
                    grace_periods=1,
                    repayment_periods=4,
                    repayment_type="equal_principal",
                    idc_mode="expense",
                )
            ],
            overdraft_interest_rate=0.15,
            minimum_cash_balance=40_000.0,
        ),
        tax=TaxConfig(
            corporate_tax_rate=0.20,
            tax_holiday_periods=2,
            loss_carry_forward_periods=5,
            dividend_payout_ratio=0.50,
        ),
        discounting=DiscountingConfig(
            discount_rate_total_inv=0.15,
            discount_rate_equity=0.18,
            economic_discount_rate=0.12,
        ),
        scenarios=[
            ScenarioConfig(id="base", name=BilingualText(en="Base Case", fa="سناریوی پایه")),
            ScenarioConfig(
                id="optimistic",
                name=BilingualText(en="Rapid Adoption", fa="رشد سریع بازار"),
                volume_multiplier=1.25,
                price_multiplier=1.05,
            ),
            ScenarioConfig(
                id="pessimistic",
                name=BilingualText(en="Slow Churn Risk", fa="فشار ریزش مشتری"),
                volume_multiplier=0.75,
                opex_multiplier=1.10,
            ),
        ],
        tree=[
            TreeNode(
                id="grp_tech_capex",
                label=BilingualText(en="Tech Investments", fa="سرمایه‌گذاری فناوری"),
                group="capex",
                children=[
                    TreeNode(
                        id="platform_ip",
                        label=BilingualText(
                            en="Core Software & R&D IP",
                            fa="توسعه هسته نرم‌افزار و IP",
                        ),
                        group="capex",
                        driver=rnd_drv,
                    ),
                    TreeNode(
                        id="cloud_hw",
                        label=BilingualText(
                            en="Edge & Compute Hardware",
                            fa="تجهیزات پردازشی و شبکه",
                        ),
                        group="capex",
                        driver=infra_drv,
                    ),
                ],
            ),
            TreeNode(
                id="grp_tech_rev",
                label=BilingualText(en="SaaS Revenues", fa="درآمدهای SaaS"),
                group="revenue",
                children=[
                    TreeNode(
                        id="saas_arr",
                        label=BilingualText(
                            en="Annual SaaS Subscriptions",
                            fa="اشتراک سالانه پلتفرم",
                        ),
                        group="revenue",
                        driver=subs_drv,
                    ),
                    TreeNode(
                        id="enterprise_setup",
                        label=BilingualText(
                            en="Enterprise Onboarding Fees",
                            fa="استقرار و سفارشی‌سازی",
                        ),
                        group="revenue",
                        driver=onboard_drv,
                    ),
                ],
            ),
            TreeNode(
                id="grp_tech_opex",
                label=BilingualText(en="SaaS Operating Costs", fa="هزینه‌های عملیاتی"),
                group="opex",
                children=[
                    TreeNode(
                        id="opex_cloud",
                        label=BilingualText(
                            en="Cloud Hosting & API Costs",
                            fa="میزبانی ابری و سرویس‌ها",  # noqa: RUF001
                        ),
                        group="opex",
                        driver=cloud_drv,
                    ),
                    TreeNode(
                        id="opex_eng",
                        label=BilingualText(
                            en="Engineering & Support Team",
                            fa="تیم مهندسی و پشتیبانی",
                        ),
                        group="opex",
                        driver=eng_drv,
                    ),
                    TreeNode(
                        id="opex_gtm",
                        label=BilingualText(en="Sales & Customer Success", fa="فروش و بازاریابی"),
                        group="opex",
                        driver=gtm_drv,
                    ),
                ],
            ),
        ],
    )


def build_agriculture_demo() -> Project:
    """Modern Hydroponic Greenhouse & Cold Storage (1C + 8P, multi-currency EUR export)."""
    land_drv = DirectDriver(values={1: 280_000.0})
    greenhouse_drv = DirectDriver(values={1: 820_000.0})
    cold_drv = DirectDriver(values={1: 310_000.0})

    domestic_drv = UnitDriver(
        unit_label=BilingualText(en="tons", fa="تن"),
        quantities={p: 950.0 for p in range(2, 10)},
        unit_price=820.0,
        price_escalation=0.02,
    )
    export_drv = UnitDriver(
        unit_label=BilingualText(en="tons", fa="تن"),
        quantities={p: 420.0 for p in range(2, 10)},
        unit_price=1_050.0,
        price_escalation=0.02,
    )

    inputs_drv = DirectDriver(values={p: 290_000.0 for p in range(2, 10)})
    energy_drv = DirectDriver(values={p: 135_000.0 for p in range(2, 10)})
    labor_drv = DirectDriver(values={p: 190_000.0 for p in range(2, 10)})

    return Project(
        name=BilingualText(
            en="Demo: Hydroponic Greenhouse Complex",
            fa="دمو: مجتمع گلخانه هیدروپونیک و سردخانه",
        ),
        description=BilingualText(
            en="Export-oriented agro-industrial greenhouse with EUR export tranche & cold chain.",
            fa="طرح کشاورزی مدرن گلخانه هیدروپونیک با فروش صادراتی یورویی و زنجیره سرد.",
        ),
        sector_id="agriculture",
        unit_scale="thousands",
        horizon=Horizon(
            construction_periods=1,
            production_periods=8,
            start_year=2026,
            capacity_utilization=[0.75, 0.90, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
        ),
        currency=CurrencyConfig(
            reference_currency="USD",
            price_basis="constant",
            default_escalation_rate=0.02,
            secondary_currencies=[SecondaryCurrency(code="EUR", rate_to_reference=1.10)],
        ),
        capex=[
            CapExItem(
                id="agro_land",
                label=BilingualText(en="Agricultural Land", fa="زمین کشاورزی"),
                category="land",
                driver=land_drv,
                depreciation_method="none",
                useful_life=50,
            ),
            CapExItem(
                id="greenhouse",
                label=BilingualText(en="Hydroponic Glasshouses", fa="سازه و تجهیزات گلخانه"),
                category="civil_works",
                driver=greenhouse_drv,
                depreciation_method="straight_line",
                useful_life=15,
                salvage_value_pct=0.10,
            ),
            CapExItem(
                id="cold_storage",
                label=BilingualText(en="Cold Storage & Sorting Line", fa="سردخانه و خط سورتینگ"),
                category="machinery_equipment",
                driver=cold_drv,
                depreciation_method="straight_line",
                useful_life=10,
                salvage_value_pct=0.10,
            ),
        ],
        revenues=[
            RevenueItem(
                id="crop_domestic",
                label=BilingualText(en="Domestic Grade Crops", fa="محصولات بازار داخلی"),
                currency="USD",
                driver=domestic_drv,
            ),
            RevenueItem(
                id="crop_export",
                label=BilingualText(en="Export Premium Crops (EUR)", fa="صادرات محصول ممتاز (EUR)"),
                currency="EUR",
                driver=export_drv,
                shadow_factor=1.15,
            ),
        ],
        opex=[
            OpExItem(
                id="agro_inputs",
                label=BilingualText(en="Seeds, Nutrients & Packaging", fa="بذر، کود و بسته‌بندی"),
                category="raw_materials",
                driver=inputs_drv,
                variable_share=0.90,
            ),
            OpExItem(
                id="agro_energy",
                label=BilingualText(en="Climate Control & Water", fa="تامین گرمایش، سرمایش و آب"),
                category="utilities",
                driver=energy_drv,
                variable_share=0.65,
            ),
            OpExItem(
                id="agro_labor",
                label=BilingualText(en="Agronomy & Greenhouse Crew", fa="کارشناسان و نیروی گلخانه"),
                category="labor",
                driver=labor_drv,
                variable_share=0.30,
                shadow_factor=0.80,
            ),
        ],
        working_capital=WorkingCapitalConfig(
            recover_at_horizon_end=True,
            items=[
                WorkingCapitalItem(
                    id="wc_ar",
                    label=BilingualText(en="Export & Wholesale Receivables", fa="مطالبات فروش"),
                    side="asset",
                    mdc=25.0,
                    base_flow="sales_revenue",
                ),
                WorkingCapitalItem(
                    id="wc_inv",
                    label=BilingualText(
                        en="Packaging & Inputs Stock",
                        fa="موجودی نهاده و بسته‌بندی",
                    ),
                    side="asset",
                    mdc=30.0,
                    base_flow="raw_materials",
                ),
            ],
        ),
        financing=FinancingConfig(
            equity=EquityContribution(
                initial_cash=80_000.0, contributions_by_period={1: 700_000.0}
            ),
            loans=[
                LoanFacility(
                    id="loan_agro",
                    label=BilingualText(en="Agri-Export Credit Line", fa="تسهیلات توسعه کشاورزی"),
                    currency="USD",
                    principal=800_000.0,
                    disbursement_by_period={1: 800_000.0},
                    interest_rate=0.075,
                    grace_periods=1,
                    repayment_periods=6,
                    repayment_type="equal_principal",
                    idc_mode="capitalize",
                )
            ],
            overdraft_interest_rate=0.13,
            minimum_cash_balance=30_000.0,
        ),
        tax=TaxConfig(
            corporate_tax_rate=0.15,
            tax_holiday_periods=2,
            loss_carry_forward_periods=4,
            dividend_payout_ratio=0.45,
        ),
        discounting=DiscountingConfig(
            discount_rate_total_inv=0.11,
            discount_rate_equity=0.14,
            economic_discount_rate=0.09,
        ),
        tree=[
            TreeNode(
                id="grp_agro_capex",
                label=BilingualText(en="Farm & Cold Chain", fa="زیرساخت گلخانه و سردخانه"),
                group="capex",
                children=[
                    TreeNode(
                        id="agro_land",
                        label=BilingualText(en="Agricultural Land", fa="زمین کشاورزی"),
                        group="capex",
                        driver=land_drv,
                    ),
                    TreeNode(
                        id="greenhouse",
                        label=BilingualText(
                            en="Hydroponic Glasshouses",
                            fa="سازه و تجهیزات گلخانه",
                        ),
                        group="capex",
                        driver=greenhouse_drv,
                    ),
                    TreeNode(
                        id="cold_storage",
                        label=BilingualText(
                            en="Cold Storage & Sorting Line",
                            fa="سردخانه و خط سورتینگ",
                        ),
                        group="capex",
                        driver=cold_drv,
                    ),
                ],
            ),
            TreeNode(
                id="grp_agro_rev",
                label=BilingualText(en="Crop Sales", fa="فروش محصولات"),
                group="revenue",
                children=[
                    TreeNode(
                        id="crop_domestic",
                        label=BilingualText(en="Domestic Grade Crops", fa="محصولات بازار داخلی"),
                        group="revenue",
                        driver=domestic_drv,
                    ),
                    TreeNode(
                        id="crop_export",
                        label=BilingualText(
                            en="Export Premium Crops (EUR)",
                            fa="صادرات محصول ممتاز (EUR)",
                        ),
                        group="revenue",
                        driver=export_drv,
                    ),
                ],
            ),
            TreeNode(
                id="grp_agro_opex",
                label=BilingualText(en="Farm Operating Costs", fa="هزینه‌های جاری گلخانه"),
                group="opex",
                children=[
                    TreeNode(
                        id="agro_inputs",
                        label=BilingualText(
                            en="Seeds, Nutrients & Packaging",
                            fa="بذر، کود و بسته‌بندی",
                        ),
                        group="opex",
                        driver=inputs_drv,
                    ),
                    TreeNode(
                        id="agro_energy",
                        label=BilingualText(
                            en="Climate Control & Water",
                            fa="تامین گرمایش، سرمایش و آب",
                        ),
                        group="opex",
                        driver=energy_drv,
                    ),
                    TreeNode(
                        id="agro_labor",
                        label=BilingualText(
                            en="Agronomy & Greenhouse Crew",
                            fa="کارشناسان و نیروی گلخانه",
                        ),
                        group="opex",
                        driver=labor_drv,
                    ),
                ],
            ),
        ],
    )


DEMO_CATALOG: tuple[DemoProjectSpec, ...] = (
    DemoProjectSpec(
        id="demo_industrial",
        title=BilingualText(
            en="Precision Auto-Parts Plant",
            fa="کارخانه قطعات دقیق خودرو",
        ),
        subtitle=BilingualText(
            en="2C+10P · $4.1M CapEx · CNC replacement cycle & senior debt",
            fa="۲+۱۰ دوره · سرمایه ۴.۱M$ · خط CNC، چرخه جایگزینی و وام ارشد",  # noqa: RUF001
        ),
        sector_id="industrial",
        factory=build_industrial_demo,
    ),
    DemoProjectSpec(
        id="demo_tech_saas",
        title=BilingualText(
            en="B2B Cloud SaaS Platform",
            fa="پلتفرم نرم‌افزاری ابری B2B",
        ),
        subtitle=BilingualText(
            en="1C+6P · Current prices · ICT 2-year tax holiday & recurring ARR",
            fa="۱+۶ دوره · قیمت جاری · معافیت مالیاتی ۲ ساله و اشتراک سالانه",  # noqa: RUF001
        ),
        sector_id="tech_saas",
        factory=build_tech_saas_demo,
    ),
    DemoProjectSpec(
        id="demo_agriculture",
        title=BilingualText(
            en="Hydroponic Greenhouse Complex",
            fa="مجتمع گلخانه هیدروپونیک و سردخانه",
        ),
        subtitle=BilingualText(
            en="1C+8P · Multi-currency EUR exports · Cold chain & agri-credit",
            fa="۱+۸ دوره · فروش صادراتی یورویی · زنجیره سرد و تسهیلات کشاورزی",  # noqa: RUF001
        ),
        sector_id="agriculture",
        factory=build_agriculture_demo,
    ),
)

_DEMO_BY_ID: dict[str, DemoProjectSpec] = {spec.id: spec for spec in DEMO_CATALOG}


def list_demo_projects() -> tuple[DemoProjectSpec, ...]:
    """Return metadata descriptors for all verified built-in demo studies."""
    return DEMO_CATALOG


def load_demo_project(demo_id: str) -> Project:
    """Instantiate a fresh copy of the requested verified demo study."""
    spec = _DEMO_BY_ID.get(demo_id)
    if spec is None:
        raise KeyError(f"Unknown demo project ID: {demo_id}")
    return spec.factory()
