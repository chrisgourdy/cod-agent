from pathlib import Path
from crewai import Agent, Crew, Process, Task
from utils.llm_factory import get_default_llm
from crewai.project import CrewBase, agent, crew, task

@CrewBase
class InboundCrew:
    agents_config = str(Path(__file__).parent.parent / "config/inbound/agents.yaml")
    tasks_config  = str(Path(__file__).parent.parent / "config/inbound/tasks.yaml")

    def gemini(self):
        return get_default_llm()

    @agent
    def qualifier(self) -> Agent:
        from tools.mailgun_tool import MailgunTool
        from tools.stripe_tool import StripeTool
        from tools.zoho_invoice_tool import ZohoInvoiceTool
        from tools.sqlite_tool import SQLiteTool
        return Agent(
            config=self.agents_config["qualifier"],
            llm=self.gemini(),
            tools=[MailgunTool(), StripeTool(), ZohoInvoiceTool(), SQLiteTool()],
            verbose=True
        )

    @agent
    def copywriter(self) -> Agent:
        from tools.mailgun_tool import MailgunTool
        from tools.sqlite_tool import SQLiteTool
        return Agent(
            config=self.agents_config["copywriter"],
            llm=self.gemini(),
            tools=[MailgunTool(), SQLiteTool()],
            verbose=True
        )

    @task
    def qualifying_inbound(self) -> Task:
        return Task(config=self.tasks_config["qualifying_inbound"])

    @task
    def generating_quote(self) -> Task:
        return Task(config=self.tasks_config["generating_quote"], human_input=True)

    @crew
    def crew(self) -> Crew:
        return Crew(agents=self.agents, tasks=self.tasks, process=Process.sequential, verbose=True)
