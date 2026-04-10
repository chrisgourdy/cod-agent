from pathlib import Path
from crewai import Agent, Crew, Process, Task
from utils.llm_factory import get_default_llm
from crewai.project import CrewBase, agent, crew, task

@CrewBase
class ProspectionCrew:
    agents_config = str(Path(__file__).parent.parent / "config/prospection/agents.yaml")
    tasks_config  = str(Path(__file__).parent.parent / "config/prospection/tasks.yaml")

    def gemini(self):
        return get_default_llm()

    @agent
    def prospector(self) -> Agent:
        from tools.web_scraper_tool import WebScraperTool
        from tools.google_maps_tool import GoogleMapsTool
        from tools.sqlite_tool import SQLiteTool
        from tools.email_validator_tool import EmailValidatorTool
        return Agent(
            config=self.agents_config["prospector"],
            llm=self.gemini(),
            tools=[WebScraperTool(), GoogleMapsTool(), SQLiteTool(), EmailValidatorTool()],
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
    def sourcing_leads(self) -> Task:
        return Task(config=self.tasks_config["sourcing_leads"])

    @task
    def writing_cold_emails(self) -> Task:
        return Task(config=self.tasks_config["writing_cold_emails"])

    @crew
    def crew(self) -> Crew:
        return Crew(agents=self.agents, tasks=self.tasks, process=Process.sequential, verbose=True)
