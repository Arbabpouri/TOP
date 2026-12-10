"""Data entry views for all 10 COMFAR input modules."""

from ui.views.data_input_view import DataInputView
from ui.views.project_setup_view import ProjectSetupView
from ui.views.results_view import ResultsView
from ui.views.taxes_discount_view import TaxesDiscountView

__all__ = ["DataInputView", "ProjectSetupView", "ResultsView", "TaxesDiscountView"]
