import sys
import logging
from pathlib import Path
import click
from src.orchestrator import PipelineOrchestrator

@click.group()
def cli():
    """Medical De-identification Pipeline CLI"""
    pass

@cli.command()
@click.option("--config", required=True, help="Path to config.yml")
def run(config):
    """Run the de-identification pipeline"""
    orch = PipelineOrchestrator(Path(config))
    summary = orch.run()
    
    print("\n" + "="*50)
    print(f"Run ID: {summary['run_id']}")
    print(f"Processed: {summary['results']['processed']}")
    print(f"Failed: {summary['results']['failed']}")
    print(f"Skipped: {summary['results']['skipped']}")
    print(f"Duration: {summary['duration_seconds']:.2f} seconds")
    if summary['failed_files']:
        print("\nFirst 5 failures:")
        for f in summary['failed_files'][:5]:
            print(f"   - {f['input_file']}: {f.get('error', 'Unknown error')}")
    print("="*50)

if __name__ == "__main__":
    cli()