"""Tech-only filter. Every title is real, taken from the stored jobs on 2027-01-01."""
import json

import pytest

from job_radar.relevance import abroad, check, hidden_reason
from job_radar.render import render
from tests.test_render import job, state_with

SHOWN = [
    "Software Engineer New Grad", "Software Engineer Internship – Technology Business Development & Client Solutions",
    "Forward Deployed AI Engineer - Mortgage - Officer", "Machine Learning Engineer Associate – Early Career - Space",
    "Business Analyst Intern, QA College Aide", "Early Career Business Operations Analyst - Connected Warfare", "Business Analyst Co-op Intern - Data and Change Management",
    "IT Intern: SAP Business Systems Analyst", "Technology Delivery Analyst", "Product Analyst Co-op", "Power BI Analyst 1",
    "Supply Chain Management Data Analyst Intern", "Sales Data Analyst Intern", "Accounting AI Solution Engineer Intern - Summer 2027",
    "Co-op Engineer - Compiler", "FrontEnd CMA (CAD) Graduate Engineer", "Web Applications Intern", "Eng II - SW", "Softwareentwickler", "SW QA Anlayst",
    "Embedded Software Engineer – Early Career", "Analog Design Engineer", "Design Verification Engineer", "FPGA Engineer - Consultant",
    "Associate Cloud Support Engineer", "Threat Intelligence Launch Intern", "Quantitative Researcher", "Quality Assurance Engineer, Associate",
    "Data Center Infrastructure Engineer – Design & Technical Support", "Information Technology Intern",
    "Business Development Analyst Intern", "Business Development Data & Analytics Intern",
    "Industrial Automation and Simulation Intern - Omniverse Product Management", "Marketing Data Intern",
]
HIDDEN = [
    "Front End Entry Level", "FRONT END/PIC", "Clinical Dietitian - St. Cloud Hospital", "Hospitalist Coordinator - St Cloud Hospital",
    "Personal Banker St Cloud MN", "barista - Store# 67531 - S ML King Jr Pkwy and Shannon Ave", "Job Developer",
    "Pre-Vocational Specialist/Job Developer", "Care Coordinator - Embedded @ Partnered-Dialysis Clinics",
    "Server Repair Technician 1", "GIS Technician", "Tester – Server Motherboard", "Data Collection Operator - Optimus",
    "AI Tutor - Irish", "Record Videos at Home for AI - $70 One-Time Task", "New York - Tax LLM - Associate - Summer/Fall 2027",
    "Technical Product Manager", "AI Product Manager Intern", "Software Product Manager Intern", "IT Web and Technical Support",
    "Legal AI Extern - Winter 2027", "Water Infrastructure Engineer", "Territory Sales Manager - Laboratory Software", "Cook",
]
VAGUE = ["Engineering Intern", "Intern", "2027 Fall Intern - Multiple Teams", "Technical Specialist", "Research Scientist Intern"]


@pytest.mark.parametrize("title", SHOWN)
def test_tech_titles_are_shown(title):
    assert check(title)[0], check(title)


@pytest.mark.parametrize("title", HIDDEN)
def test_other_titles_are_hidden(title):
    assert not check(title)[0], check(title)


@pytest.mark.parametrize("title", VAGUE)
def test_vague_titles_are_shown(title):
    assert check(title)[:2] == (True, "vague")


@pytest.mark.parametrize("loc", ["Toronto, ON, Canada", "London, UK", "London", "Remote in Canada", "Remote in Jersey", "Canada", "Hong Kong",
                                 "Warwick, England, United Kingdom", "Bedford, NS, Canada", "Melbourne VIC, Australia",
                                 "Toronto, ON", "Vancouver, BC", "Canada (Remote)", "Remote - Canada", "Toronto", "Bengaluru", "London, Ontario",
                                 "Remote (UK)", "CAN Kanata (2), ON", "Hybrid - London, UK", "remote, canada"])
def test_abroad(loc):
    assert abroad(loc)


@pytest.mark.parametrize("loc", ["Little Canada, MN", "Los Alamos, New Mexico, United States", "New Mexico", "Georgia", "Indianapolis, IN", "NYC", "SF",
                                 "Remote", "Remote in USA", "Cambridge, MA", "London, KY", "Remote - Toronto, Canada +2",
                                 "Vancouver, WA", "Ontario, CA", "Paris, TX", "Dublin, OH", "US or Canada", "New London, CT", "Washington, DC", "Puerto Rico",
                                 "Melbourne, FL", "Waterloo, IA", "Berlin, NH", "Manchester (Hybrid)"])
def test_usa_or_unclear(loc):
    assert not abroad(loc)


def test_job_open_in_both_countries_is_shown():
    assert hidden_reason(job(1, locs=["Toronto, ON, Canada", "Austin, TX"])) == ""
    assert hidden_reason(job(1, locs=["Toronto, ON, Canada", "London, UK"])) == "Not in the USA"
    assert hidden_reason(job(1, locs=[])) == ""


def test_hidden_jobs_leave_pages_but_are_logged_and_kept(tmp_path):
    jobs = [job(1), job(2, title="Server Repair Technician 1"), job(3, locs=["London, UK"]), job(4, title="Job Developer")]
    st = state_with(jobs, tmp_path)
    render(st, tmp_path)
    page = (tmp_path / "jobs" / "2026-12-09.md").read_text()
    assert "**1 new**" in page and "Job Developer" not in page
    assert "Repair" not in page and "London" not in page
    log = (tmp_path / "jobs" / "hidden.csv").read_text()
    assert log.count("\n") == 4 and "Unwanted role" in log and "Not in the USA" in log
    assert json.loads((tmp_path / "site-data" / "index.json").read_text())["days"][0]["new"] == 1
    assert len(st.jobs) == 4


def test_day_with_only_hidden_jobs_keeps_an_empty_page(tmp_path):
    render(state_with([job(1, title="Cook")], tmp_path), tmp_path)
    assert "No new jobs yet today" in (tmp_path / "jobs" / "2026-12-09.md").read_text()


@pytest.mark.parametrize("title", [
    "PDK Engineer Intern", "GTM Engineer", "Engineer I-Applications", "Engineer II, Integration - New Grad - 6202", "Early Career Engineering Internships and New-Grad Roles",
    "2027 Intern - Applied and Research Scientist/Engineer", "Engineering Intern, Pathfinding (Summer 2027)", "Technology Intern - Merchandising", "Data Collection Engineer Intern",
    "Technical Support Engineer - Software - Application Support", "Research Intern - OneDrive - SharePoint", "Validation Intern", "Graduate Recruitment Opportunities (GRO) - Technology"])
def test_tech_jobs_once_hidden_by_mistake(title):
    assert check(title)[0]


@pytest.mark.parametrize("title", [
    "AI Data Collection Associate", "Technical Support Consultant Intern", "Sustainability Engineer Intern", "Implementation Specialist Level 1", "Infrastructure Engineering Intern - Civil / Mechanical",
    "Engineering Technician", "Metal Casting - Research Scientist", "Technical Product Manager Intern"])
def test_still_hidden(title):
    assert not check(title)[0]
