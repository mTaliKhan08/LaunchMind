import multiprocessing
import time
import logging
import argparse
from config import Config
from message_bus import MessageBus
from llm_client import LLMClient
from tools.github_tool import GitHubTool
from tools.slack_tool import SlackTool
from tools.email_tool import EmailTool
from agents.ceo_agent import CEOAgent
from agents.product_agent import ProductAgent
from agents.engineer_agent import EngineerAgent
from agents.marketing_agent import MarketingAgent
from agents.qa_agent import QAAgent
from state_manager import StateManager
from colorama import init, Fore, Style

# Initialize colorama
init(autoreset=True)

# Configure logging
logging.basicConfig(level=Config.LOG_LEVEL, format='%(asctime)s [%(name)s] %(levelname)s: %(message)s')
logger = logging.getLogger("main")

def run_agent(agent_class, llm_client, message_bus, extra_tool=None):
    """Function to run an agent in a separate process"""
    if extra_tool:
        if isinstance(extra_tool, tuple):
            agent = agent_class(llm_client, message_bus, *extra_tool)
        else:
            agent = agent_class(llm_client, message_bus, extra_tool)
    else:
        agent = agent_class(llm_client, message_bus)
    
    try:
        agent.listen_and_act()
    except KeyboardInterrupt:
        pass

def main():
    parser = argparse.ArgumentParser(description="LaunchMind: Multi-Agent Startup Incubator")
    parser.add_argument("--idea", type=str, help="The startup idea to incubator", 
                        default="A mobile app that connects students with local tutors")
    args = parser.parse_args()

    print(f"\n{Fore.CYAN}{Style.BRIGHT}🚀 LaunchMind Multi-Agent System Initialization...{Style.RESET_ALL}")
    
    if not Config.validate():
        print(f"{Fore.RED}❌ Missing critical configuration. Check your .env file.{Style.RESET_ALL}")
        return

    # Infrastructure
    bus = MessageBus()
    state = StateManager()
    
    # Deriving session name from idea
    startup_name = args.idea.split()[:3]
    startup_name = "_".join(startup_name) if startup_name else "InvoTrack"
    bus.set_session_name(startup_name)
    state.set_session_name(bus.session_name)
    
    # LLM Clients (Mixed providers as requested)
    ceo_llm = LLMClient("gemini", "gemini-1.5-pro")
    product_llm = LLMClient("gemini", "gemini-1.5-flash")
    engineer_llm = LLMClient("groq", "llama-3.3-70b-versatile")
    marketing_llm = LLMClient("gemini", "gemini-1.5-flash")
    qa_llm = LLMClient("gemini", "gemini-1.5-pro")

    # Tools
    github = GitHubTool()
    slack = SlackTool()
    email = EmailTool()

    # Define Agent Processes
    processes = []
    
    # Agents with their tools
    agent_configs = [
        (ProductAgent, product_llm, None),
        (EngineerAgent, engineer_llm, github),
        (MarketingAgent, marketing_llm, (slack, email)),
        (QAAgent, qa_llm, github),
    ]

    print(f"{Fore.GREEN}✅ Starting sub-agents...{Style.RESET_ALL}")
    for agent_class, llm, tools in agent_configs:
        p = multiprocessing.Process(target=run_agent, args=(agent_class, llm, bus, tools))
        p.daemon = True
        p.start()
        processes.append(p)

    time.sleep(2) # Wait for agents to subscribe
    
    # Start the CEO in the main process
    print(f"{Fore.YELLOW}👑 Starting CEO Agent...{Style.RESET_ALL}")
    ceo = CEOAgent(ceo_llm, bus, state, slack)
    
    # Record starting time
    start_time = time.time()
    
    print(f"{Fore.MAGENTA}{Style.BRIGHT}\n=== NEW PROJECT LAUNCHED ==={Style.RESET_ALL}")
    print(f"{Fore.WHITE}Idea: {args.idea}\n{Style.RESET_ALL}")
    
    try:
        # Step 1: Trigger the project
        ceo.start_project(args.idea)
        
        # Step 2: Keep CEO listening for results and feedback loops
        # This will run until all phases are complete or user stops
        ceo.listen_and_act()
        
    except KeyboardInterrupt:
        print(f"\n{Fore.RED}🛑 Stopping LaunchMind...{Style.RESET_ALL}")
    finally:
        for p in processes:
            p.terminate()
        
        duration = time.time() - start_time
        print(f"\n{Fore.CYAN}Total Execution Time: {duration:.2f} seconds")
        print(f"{Fore.CYAN}Check 'message_log.json' for the full execution trace.{Style.RESET_ALL}")

if __name__ == "__main__":
    main()
