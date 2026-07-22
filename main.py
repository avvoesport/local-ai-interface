import typer
from rich.console import Console
from agent import Agent

app = typer.Typer(help="Local Agentic CLI powered by Ollama.")
console = Console()

@app.command()
def chat(model: str = typer.Option("qwen3:8b", help="The Ollama model to use.")):
    """
    Start an interactive chat session with the local agent.
    """
    console.print(f"[bold green]Starting Local Agent CLI (Model: {model})[/bold green]")
    console.print("Type 'exit' or 'quit' to end the session.\n")
    
    agent = Agent(model=model)
    
    while True:
        try:
            user_input = typer.prompt("You", prompt_suffix="> ")
            if user_input.lower() in ['exit', 'quit']:
                console.print("[green]Goodbye![/green]")
                break
            
            if not user_input.strip():
                continue
                
            agent.process_message(user_input)
            console.print("-" * 40)
            
        except typer.Abort:
            console.print("\n[green]Goodbye![/green]")
            break
        except KeyboardInterrupt:
            console.print("\n[green]Goodbye![/green]")
            break

@app.command()
def ask(
    question: str, 
    model: str = typer.Option("qwen3:8b", help="The Ollama model to use.")
):
    """
    Ask the agent a single question.
    """
    agent = Agent(model=model)
    agent.process_message(question)

if __name__ == "__main__":
    app()
