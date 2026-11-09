import typer

app = typer.Typer()

@app.command()

def main() -> None:
    typer.echo("Concurrent web fetcher")

if __name__ == "__main__":
    app()