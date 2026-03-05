/**
 * DrilldownRegistry — Maps drilldown_type → Modal Component
 * Clean dispatch table for CompanyInsightsPage
 */
import { RevenueGrossModal, RevenueRetentionModal, RevenueNetModal, RevenueDeductionModal } from './RevenueModals';
import { CostDKModal, CostWalletModal, CostSalaryModal, CostP2Modal, CostOtherModal, CostTotalModal } from './CostModals';
import { ProfitGrossModal, ProfitGrossPctModal, ProfitNetModal, ProfitNetPctModal } from './ProfitModals';
import { PaymentByTypeModal, PaymentAllModal, DuesByTypeModal } from './PaymentDuesModals';
import { FinanceFDModal, FinanceBGModal, FinanceInterestModal } from './FinanceModals';
import { AnalysisBillPctModal, IncomeTotalModal, IncomeBySourceModal, MaterialRatesModal } from './MiscModals';

/**
 * Returns the dedicated modal component for a given drilldown_type.
 * Returns null for legacy types (handled separately in CompanyInsightsPage).
 */
export const getDrilldownModal = (drilldownType) => {
  const REGISTRY = {
    // Revenue (6)
    revenue_gross:      RevenueGrossModal,
    revenue_retention:  RevenueRetentionModal,
    revenue_net:        RevenueNetModal,
    revenue_gst:        RevenueDeductionModal,
    revenue_tds:        RevenueDeductionModal,
    revenue_other_ded:  RevenueDeductionModal,

    // Cost (6)
    cost_dk:            CostDKModal,
    cost_wallet:        CostWalletModal,
    cost_salary:        CostSalaryModal,
    cost_p2:            CostP2Modal,
    cost_other:         CostOtherModal,
    cost_total_expense: CostTotalModal,

    // Profit (4)
    profit_gross:       ProfitGrossModal,
    profit_gross_pct:   ProfitGrossPctModal,
    profit_net:         ProfitNetModal,
    profit_net_pct:     ProfitNetPctModal,

    // Payments (2)
    payment_by_type:    PaymentByTypeModal,
    payment_all:        PaymentAllModal,

    // Dues (1)
    dues_by_type:       DuesByTypeModal,

    // Finance (3)
    finance_fd:         FinanceFDModal,
    finance_bg:         FinanceBGModal,
    finance_interest:   FinanceInterestModal,

    // Analysis + Income + Material (4)
    analysis_bill_pct:  AnalysisBillPctModal,
    income_total:       IncomeTotalModal,
    income_by_source:   IncomeBySourceModal,
    material_rates:     MaterialRatesModal,

    // Salary (reuses CostSalaryModal)
    salary_all:         CostSalaryModal,
  };

  return REGISTRY[drilldownType] || null;
};
