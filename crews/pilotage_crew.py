from pathlib import Path
from crewai import Agent, Crew, Process, Task
from utils.llm_factory import get_default_llm
from crewai.project import CrewBase, agent, crew, task

@CrewBase
class PilotageCrew:
    agents_config = str(Path(__file__).parent.parent / "config/pilotage/agents.yaml")
    tasks_config  = str(Path(__file__).parent.parent / "config/pilotage/tasks.yaml")

    def claude(self):
        return LLM(
            model="claude-sonnet-4-5",
            api_key=__import__('os').getenv("GEMINI_API_KEY")
        )

    @agent
    def controller(self) -> Agent:
        from tools.stripe_tool import StripeTool
        from tools.sqlite_tool import SQLiteTool
        from tools.mailgun_tool import MailgunTool
        return Agent(
            config=self.agents_config["controller"],
            llm=self.claude(),
            tools=[StripeTool(), SQLiteTool(), MailgunTool()],
            verbose=True
        )

    @task
    def generating_daily_report(self) -> Task:
        return Task(config=self.tasks_config["generating_daily_report"])

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True
        )
