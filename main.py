import multiprocessing
import time
import logging
import argparse
from datetime import datetime
from typing import Any, List, Optional, Tuple, Union
from config import Config
from message_bus import MessageBus
from llm_client import LLMClient
from tools.slack_tool import SlackTool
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

def run_agent(
    agent_class: Any,
    provider: str,
    model: str,
    session_name: str,
    extra_tool: Optional[Union[str, Tuple[str, str]]] = None,
    api_key: Optional[str] = None,
):
    """Function to run an agent in a separate process"""
    from message_bus import MessageBus
    from state_manager import StateManager
    from llm_client import LLMClient
    from tools.github_tool import GitHubTool
    from tools.slack_tool import SlackTool
    from tools.email_tool import EmailTool

    # Recreate non-picklable objects inside the child process
    message_bus = MessageBus()
    message_bus.set_session_name(session_name)

    state = StateManager()
    state.set_session_name(session_name)

    llm_client = LLMClient(provider, model, api_key=api_key)

    if extra_tool == "github":
        tool = GitHubTool()
        agent = agent_class(llm_client, message_bus, tool)

    elif extra_tool == ("slack", "email"):
        slack = SlackTool()
        email = EmailTool()
        agent = agent_class(llm_client, message_bus, slack, email)

    elif extra_tool is None:
        agent = agent_class(llm_client, message_bus)

    else:
        raise ValueError(f"Unknown tool spec: {extra_tool}")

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
    session_name = f"{startup_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    bus.set_session_name(session_name)
    state.set_session_name(bus.session_name)
    
    # LLM Clients (role-based API keys and models)
    ceo_llm = LLMClient(
        "groq",
        Config.GROQ_MODEL_CEO,
        api_key=Config.GROQ_API_KEY_CEO or Config.GROQ_API_KEY,
    )

    # Tools
    slack = SlackTool()

    # Define Agent Processes
    processes: List[multiprocessing.Process] = []
    
    # Agents with their tools
    agent_configs: List[Tuple[Any, str, str, Optional[Union[str, Tuple[str, str]]], Optional[str]]] = [
        (
            ProductAgent,
            "groq",
            Config.GROQ_MODEL_PM,
            None,
            Config.GROQ_API_KEY_PM or Config.GROQ_API_KEY,
        ),
        (
            EngineerAgent,
            "groq",
            Config.GROQ_MODEL_ENGINEER,
            "github",
            Config.GROQ_API_KEY_ENGINEER or Config.GROQ_API_KEY,
        ),
        (
            MarketingAgent,
            "groq",
            Config.GROQ_MODEL_PM,
            ("slack", "email"),
            Config.GROQ_API_KEY_PM or Config.GROQ_API_KEY,
        ),
        (
            QAAgent,
            "groq",
            Config.GROQ_MODEL_QA,
            "github",
            Config.GROQ_API_KEY_QA or Config.GROQ_API_KEY,
        ),
    ]

    print(f"{Fore.GREEN}✅ Starting sub-agents...{Style.RESET_ALL}")
    for agent_class, provider, model, tools, api_key in agent_configs:
        p = multiprocessing.Process(
            target=run_agent,
            args=(agent_class, provider, model, bus.session_name, tools, api_key)
        )
        p.daemon = True
        p.start()
        processes.append(p)
        print(f"{Fore.GREEN}  ✓ Started {agent_class.__name__}{Style.RESET_ALL}")

    print(f"{Fore.CYAN}⏳ Waiting 3 seconds for all agents to be ready...{Style.RESET_ALL}")
    time.sleep(3)
    
    # Check that processes are still alive
    if any(not p.is_alive() for p in processes):
        print(f"{Fore.RED}❌ ERROR: One or more agent processes died!{Style.RESET_ALL}")
        for i, p in enumerate(processes):
            if not p.is_alive():
                print(f"{Fore.RED}   Process {i} is dead (exitcode: {p.exitcode}){Style.RESET_ALL}")
        for p in processes:
            p.terminate()
        return
    
    print(f"{Fore.GREEN}✅ All agents ready!{Style.RESET_ALL}")
    
    # Give agents extra time to fully subscribe to Redis streams
    # This is critical to avoid race conditions where TASK is sent before Product subscribes
    print(f"{Fore.CYAN}⏳ Waiting 10 more seconds to ensure all agents are fully subscribed...{Style.RESET_ALL}")
    time.sleep(10)
    print(f"{Fore.GREEN}✅ All agents fully subscribed!{Style.RESET_ALL}")
    
    # Start the CEO in the main process
    print(f"{Fore.GREEN}✅ Creating CEO Agent...{Style.RESET_ALL}")
    try:
        ceo = CEOAgent(ceo_llm, bus, state, slack)
        print(f"{Fore.GREEN}✅ CEO Agent created successfully!{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}❌ ERROR creating CEO: {e}{Style.RESET_ALL}")
        for p in processes:
            p.terminate()
        return
    
    # Record starting time
    start_time = time.time()
    
    print(f"{Fore.MAGENTA}{Style.BRIGHT}\n=== NEW PROJECT LAUNCHED ==={Style.RESET_ALL}")
    print(f"{Fore.WHITE}Idea: {args.idea}\n{Style.RESET_ALL}")
    
    try:
        # Final safety delay: Give sub-agents time to call listen_for_agent() before CEO sends messages
        print(f"{Fore.CYAN}⏳ Final 3-second buffer before CEO sends tasks...{Style.RESET_ALL}")
        time.sleep(3)
        
        # Step 1: Trigger the project
        print(f"{Fore.CYAN}📋 Calling start_project()...{Style.RESET_ALL}")
        ceo.start_project(args.idea)
        print(f"{Fore.CYAN}✅ start_project() completed. Entering CEO listen loop...{Style.RESET_ALL}")
        
        # Step 2: Keep CEO listening for results and feedback loops
        # This will run until all phases are complete or user stops
        ceo.listen_and_act()
        
    except KeyboardInterrupt:
        print(f"\n{Fore.RED}🛑 Interrupted by user. Stopping LaunchMind...{Style.RESET_ALL}")
    except Exception as e:
        print(f"\n{Fore.RED}❌ ERROR during execution: {e}{Style.RESET_ALL}")
        import traceback
        traceback.print_exc()
    finally:
        for p in processes:
            p.terminate()
        
        duration = time.time() - start_time
        print(f"\n{Fore.CYAN}⏱️  Total Execution Time: {duration:.2f} seconds{Style.RESET_ALL}")
        print(f"{Fore.CYAN}📋 Check logs/{session_name}.json for the full execution trace.{Style.RESET_ALL}")

if __name__ == "__main__":
    main()
