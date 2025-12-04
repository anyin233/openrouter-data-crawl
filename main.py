#!/usr/bin/env python3
"""
OpenRouter Rankings Data Crawler

Main entry point for scraping OpenRouter rankings and generating visualizations.

Usage:
    python main.py                  # Run both scraper and visualizer
    python main.py --scrape         # Only scrape data
    python main.py --visualize      # Only create visualizations
    python main.py --sample         # Use sample data (for demo/testing)
"""

import argparse
import asyncio
import os
import sys
from datetime import datetime


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="OpenRouter Rankings Data Crawler and Visualizer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py                  # Full pipeline: scrape + visualize
    python main.py --scrape         # Only scrape data
    python main.py --visualize      # Only visualize existing data
    python main.py --sample         # Create and visualize sample data
    python main.py --categories programming roleplay  # Specific categories
        """
    )

    parser.add_argument(
        '--scrape', '-s',
        action='store_true',
        help='Only run the scraper (skip visualization)'
    )

    parser.add_argument(
        '--visualize', '-v',
        action='store_true',
        help='Only run visualization on existing data'
    )

    parser.add_argument(
        '--sample',
        action='store_true',
        help='Use sample data instead of scraping (for demo/testing)'
    )

    parser.add_argument(
        '--categories', '-c',
        nargs='+',
        default=None,
        help='Specific categories to scrape (default: all)'
    )

    parser.add_argument(
        '--timespans', '-t',
        nargs='+',
        choices=['day', 'week', 'month'],
        default=['day', 'week', 'month'],
        help='Timespans to scrape (default: all)'
    )

    parser.add_argument(
        '--output-dir', '-o',
        default='data',
        help='Output directory for data files (default: data)'
    )

    parser.add_argument(
        '--figures-dir', '-f',
        default='figures',
        help='Output directory for figures (default: figures)'
    )

    parser.add_argument(
        '--headless',
        action='store_true',
        default=True,
        help='Run browser in headless mode (default: True)'
    )

    parser.add_argument(
        '--show-browser',
        action='store_true',
        help='Show browser window during scraping'
    )

    return parser.parse_args()


async def run_scraper(args):
    """Run the scraper."""
    from scraper import OpenRouterRankingsScraper, CATEGORIES, TIMESPANS
    import json

    os.makedirs(args.output_dir, exist_ok=True)

    categories = args.categories if args.categories else CATEGORIES
    timespans = args.timespans

    headless = not args.show_browser

    print("=" * 60)
    print("OpenRouter Rankings Scraper")
    print("=" * 60)
    print(f"Categories: {len(categories)}")
    print(f"Timespans: {timespans}")
    print(f"Headless: {headless}")
    print("=" * 60)

    async with OpenRouterRankingsScraper(headless=headless) as scraper:
        all_data = {
            "scrape_timestamp": datetime.now().isoformat(),
            "categories": {},
        }

        for category in categories:
            category_name = category if category else "all"
            all_data["categories"][category_name] = {}

            for timespan in timespans:
                print(f"\n--- Scraping {category_name} / {timespan} ---")
                data = await scraper.scrape_category(category, timespan)
                all_data["categories"][category_name][timespan] = data
                await asyncio.sleep(1)

        # Save data
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = os.path.join(args.output_dir, f"rankings_{timestamp}.json")

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, indent=2, default=str, ensure_ascii=False)

        print(f"\n{'=' * 60}")
        print(f"Data saved to {output_file}")
        print(f"{'=' * 60}")

        return output_file


def run_visualizer(args, data_file=None):
    """Run the visualizer."""
    from visualizer import RankingsVisualizer, create_sample_data
    import glob

    # Create figures directory
    os.makedirs(args.figures_dir, exist_ok=True)

    # Find data file
    if data_file:
        files = [data_file]
    else:
        files = glob.glob(f"{args.output_dir}/rankings_*.json")

    if not files:
        if args.sample:
            print("Creating sample data for visualization...")
            create_sample_data()
            files = glob.glob(f"{args.output_dir}/rankings_*.json")
        else:
            print(f"No data files found in {args.output_dir}/")
            print("Run with --scrape first or use --sample for demo data")
            return

    # Use the most recent file
    latest_file = max(files, key=os.path.getmtime)
    print(f"\nUsing data file: {latest_file}")

    # Create visualizer
    visualizer = RankingsVisualizer(data_path=latest_file)
    visualizer.output_dir = args.figures_dir

    # Print summary
    print(visualizer.generate_summary_report())

    # Get all models
    models = visualizer.get_all_models()

    if models:
        print(f"\n{'=' * 60}")
        print(f"Creating visualizations for {len(models)} models...")
        print(f"{'=' * 60}")

        # Create individual model figures
        for model in models:
            # Create figure for each timespan
            for timespan in ['day', 'week', 'month']:
                visualizer.create_model_figure(model, timespan=timespan, save=True)

            # Create combined timespan figure
            visualizer.create_all_timespans_figure(model, save=True)

        # Create category comparison figures
        print("\nCreating category comparison figures...")
        categories = list(set(
            cat for model_data in visualizer.processed_data.values()
            for cat in model_data.keys()
        ))

        for category in categories:
            for timespan in ['day', 'week', 'month']:
                visualizer.create_category_comparison_figure(
                    category=category,
                    timespan=timespan,
                    top_n=15,
                    save=True
                )

        print(f"\n{'=' * 60}")
        print(f"All figures saved to {args.figures_dir}/")
        print(f"{'=' * 60}")
    else:
        print("No processable model data found in the data file.")


def main():
    """Main entry point."""
    args = parse_args()

    # Handle sample data mode
    if args.sample:
        from visualizer import create_sample_data
        os.makedirs(args.output_dir, exist_ok=True)
        create_sample_data()
        run_visualizer(args)
        return

    # Determine what to run
    run_scrape = args.scrape or (not args.scrape and not args.visualize)
    run_viz = args.visualize or (not args.scrape and not args.visualize)

    data_file = None

    # Run scraper
    if run_scrape:
        try:
            data_file = asyncio.run(run_scraper(args))
        except Exception as e:
            print(f"Scraper failed: {e}")
            print("\nTip: Use --sample to work with demo data instead")
            if not run_viz:
                return

    # Run visualizer
    if run_viz:
        try:
            run_visualizer(args, data_file)
        except Exception as e:
            print(f"Visualizer failed: {e}")
            raise


if __name__ == "__main__":
    main()
