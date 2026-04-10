from pathlib import Path
from crewai import Agent, Crew, Process, Task
from utils.llm_factory import get_default_llm, get_production_llm
from crewai.project import CrewBase, agent, crew, task

@CrewBase
class ProductionCrew:
    agents_config = str(Path(__file__).parent.parent / "config/production/agents.yaml")
    tasks_config  = str(Path(__file__).parent.parent / "config/production/tasks.yaml")

    def gemini(self):
        return get_default_llm()

    def claude(self):
        return get_production_llm()

    @agent
    def producer(self) -> Agent:
        from tools.netlify_tool import NetlifyTool
        from tools.gotenberg_tool import GotenbergTool
        from tools.pagespeed_tool import PageSpeedTool
        from tools.dataforseo_tool import DataForSEOTool
        from tools.zip_tool import ZipTool
        from tools.sqlite_tool import SQLiteTool
        return Agent(
            config=self.agents_config["producer"],
            llm=self.claude(),
            tools=[NetlifyTool(), GotenbergTool(), PageSpeedTool(),
                   DataForSEOTool(), ZipTool(), SQLiteTool()],
            verbose=True
        )

    @agent
    def delivery_agent(self) -> Agent:
        from tools.mailgun_tool import MailgunTool
        from tools.zoho_invoice_tool import ZohoInvoiceTool
        from tools.sqlite_tool import SQLiteTool
        return Agent(
            config=self.agents_config["delivery_agent"],
            llm=self.gemini(),
            tools=[MailgunTool(), ZohoInvoiceTool(), SQLiteTool()],
            verbose=True
        )

    @task
    def producing_sprint_page(self) -> Task:
        return Task(config=self.tasks_config["producing_sprint_page"])

    @task
    def producing_scan_seo(self) -> Task:
        return Task(config=self.tasks_config["producing_scan_seo"])

    @task
    def delivering_order(self) -> Task:
        return Task(config=self.tasks_config["delivering_order"])

    @task
    def following_up(self) -> Task:
        return Task(config=self.tasks_config["following_up"])

    @crew
    def crew(self) -> Crew:
        return Crew(agents=self.agents, tasks=self.tasks, process=Process.sequential, verbose=True)
