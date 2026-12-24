"""The list of agents. The API, the CLI and the Central Command all start here."""
from .agents.a01_ad_copywriter import AdCopywriter
from .agents.a02_content_pulse import ContentPulse
from .agents.a03_content_forge import ContentForge
from .agents.a04_local_seo import LocalSeo
from .agents.a05_lead_detective import LeadDetective
from .agents.a06_proposal import ProposalCraft
from .agents.a07_objection import ObjectionManager
from .agents.a08_translator import TechnicalTranslator
from .agents.a09_debt_collector import DebtCollector
from .agents.a10_crisis_feedback import CrisisFeedback
from .agents.a11_clip_finder import ClipFinder
from .agents.a12_buying_signals import BuyingSignals
from .agents.a13_form_qualifier import FormQualifier
from .agents.a14_cv_screener import CvScreener
from .agents.a15_meeting_facilitator import MeetingFacilitator
from .agents.a16_contract_auditor import ContractAuditor
from .agents.a17_onboarding import Onboarding
from .agents.a18_expense_analyst import ExpenseAnalyst
from .agents.a19_smart_faq import SmartFaq
from .agents.a20_returns import ReturnsAssistant
from .core.contract import Agent
from .core.errors import AgentError

AGENTS: dict[str, type[Agent]] = {a.id: a for a in (
    AdCopywriter, ContentPulse, ContentForge, LocalSeo, LeadDetective, ProposalCraft, ObjectionManager, TechnicalTranslator, DebtCollector, CrisisFeedback,
    ClipFinder, BuyingSignals, FormQualifier, CvScreener, MeetingFacilitator, ContractAuditor, Onboarding, ExpenseAnalyst, SmartFaq, ReturnsAssistant)}


def get_agent(agent_id: str) -> Agent:
    a = AGENTS.get(str(agent_id).zfill(2))
    if a is None:
        raise AgentError("UNKNOWN_AGENT", f"There is no agent {agent_id}.")
    return a()


def describe(a: type[Agent]) -> dict:
    return {"id": a.id, "name": a.name, "tagline": a.tagline, "version": a.version, "needs": list(a.needs)}
