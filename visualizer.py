#!/usr/bin/env python3
"""
OpenRouter Rankings Visualizer

This script creates visualizations for model token consumption across categories.
Each model gets a figure showing its usage distribution across different categories.
"""

import json
import os
import re
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict

import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np


# Define a color palette for categories
CATEGORY_COLORS = {
    "all": "#3498db",
    "roleplay": "#e74c3c",
    "programming": "#2ecc71",
    "programming/scripting": "#27ae60",
    "marketing": "#9b59b6",
    "marketing/seo": "#8e44ad",
    "technology": "#f39c12",
    "technology/web": "#e67e22",
    "science": "#1abc9c",
    "translation": "#34495e",
    "legal": "#7f8c8d",
    "finance": "#16a085",
    "health": "#c0392b",
    "trivia": "#d35400",
    "academia": "#2980b9",
}


def parse_token_count(token_str: str) -> int:
    """Parse token count from string (handles K, M, B, T suffixes)."""
    if not token_str or not isinstance(token_str, str):
        return 0

    # Clean the string
    token_str = token_str.strip().upper().replace(',', '').replace(' ', '')

    # Extract numeric part with possible suffix
    match = re.search(r'([\d.]+)\s*([KMBT])?', token_str)
    if not match:
        return 0

    try:
        number = float(match.group(1))
        suffix = match.group(2)

        multipliers = {
            'T': 1_000_000_000_000,
            'B': 1_000_000_000,
            'M': 1_000_000,
            'K': 1_000,
            None: 1
        }

        return int(number * multipliers.get(suffix, 1))
    except (ValueError, TypeError):
        return 0


def format_token_count(count: int) -> str:
    """Format token count with appropriate suffix for display."""
    if count >= 1_000_000_000_000:
        return f"{count / 1_000_000_000_000:.1f}T"
    elif count >= 1_000_000_000:
        return f"{count / 1_000_000_000:.1f}B"
    elif count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    elif count >= 1_000:
        return f"{count / 1_000:.1f}K"
    else:
        return str(count)


class RankingsVisualizer:
    """Creates visualizations for OpenRouter rankings data."""

    def __init__(self, data_path: str = None, data: Dict = None):
        """
        Initialize with either a path to JSON file or data dict.

        Args:
            data_path: Path to the rankings JSON file
            data: Rankings data dictionary
        """
        if data:
            self.data = data
        elif data_path:
            with open(data_path, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
        else:
            raise ValueError("Must provide either data_path or data")

        self.output_dir = "figures"
        os.makedirs(self.output_dir, exist_ok=True)

        # Process data into usable format
        self.processed_data = self._process_data()

    def _process_data(self) -> Dict[str, Dict[str, Dict[str, int]]]:
        """
        Process raw data into a structured format.

        Returns:
            Dict[model_name, Dict[category, Dict[timespan, token_count]]]
        """
        processed = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))

        categories_data = self.data.get("categories", {})

        for category, timespans in categories_data.items():
            for timespan, timespan_data in timespans.items():
                models = timespan_data.get("models", [])

                for model_entry in models:
                    # Handle different data formats
                    model_name = None
                    token_count = 0

                    if isinstance(model_entry, dict):
                        # Try to extract model name
                        model_name = model_entry.get("model") or model_entry.get("name")

                        # Try to extract token count
                        tokens = model_entry.get("tokens") or model_entry.get("token_count") or model_entry.get("usage")
                        if isinstance(tokens, str):
                            token_count = parse_token_count(tokens)
                        elif isinstance(tokens, (int, float)):
                            token_count = int(tokens)

                        # If we have raw text, try to parse it
                        if not model_name and "text" in model_entry:
                            text = model_entry["text"]
                            # Try to extract model name from text (first line or before numbers)
                            parts = text.split('\n')[0].split()
                            if parts:
                                model_name = parts[0] if len(parts) == 1 else ' '.join(parts[:2])

                    if model_name and token_count > 0:
                        processed[model_name][category][timespan] = token_count

        return dict(processed)

    def get_all_models(self) -> List[str]:
        """Get list of all model names."""
        return list(self.processed_data.keys())

    def get_model_data(self, model_name: str) -> Dict[str, Dict[str, int]]:
        """Get data for a specific model."""
        return self.processed_data.get(model_name, {})

    def create_model_figure(
        self,
        model_name: str,
        timespan: str = "week",
        save: bool = True,
        show: bool = False
    ) -> Optional[plt.Figure]:
        """
        Create a bar chart showing token consumption across categories for a model.

        Args:
            model_name: Name of the model to visualize
            timespan: Which timespan to use (day, week, month)
            save: Whether to save the figure to a file
            show: Whether to display the figure

        Returns:
            matplotlib Figure object or None if no data
        """
        model_data = self.get_model_data(model_name)

        if not model_data:
            print(f"No data found for model: {model_name}")
            return None

        # Extract data for the specified timespan
        categories = []
        tokens = []
        colors = []

        for category, timespan_data in model_data.items():
            token_count = timespan_data.get(timespan, 0)
            if token_count > 0:
                categories.append(category)
                tokens.append(token_count)
                colors.append(CATEGORY_COLORS.get(category, "#3498db"))

        if not categories:
            print(f"No data for model {model_name} in timespan {timespan}")
            return None

        # Create figure
        fig, ax = plt.subplots(figsize=(12, 6))

        # Create bar chart
        bars = ax.bar(categories, tokens, color=colors, edgecolor='white', linewidth=0.7)

        # Add value labels on top of bars
        for bar, token_count in zip(bars, tokens):
            height = bar.get_height()
            ax.annotate(
                format_token_count(token_count),
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha='center', va='bottom',
                fontsize=9, fontweight='bold'
            )

        # Customize the chart
        ax.set_xlabel('Category', fontsize=12, fontweight='bold')
        ax.set_ylabel('Token Consumption', fontsize=12, fontweight='bold')
        ax.set_title(
            f'Token Consumption by Category: {model_name}\n(Timespan: {timespan})',
            fontsize=14, fontweight='bold', pad=20
        )

        # Rotate x-axis labels for readability
        plt.xticks(rotation=45, ha='right')

        # Add grid for readability
        ax.yaxis.grid(True, linestyle='--', alpha=0.7)
        ax.set_axisbelow(True)

        # Format y-axis with custom formatter
        def format_y(value, pos):
            return format_token_count(int(value))
        ax.yaxis.set_major_formatter(plt.FuncFormatter(format_y))

        plt.tight_layout()

        if save:
            # Clean model name for filename
            clean_name = re.sub(r'[^\w\-_]', '_', model_name)
            filename = f"{clean_name}_{timespan}.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.savefig(filepath, dpi=150, bbox_inches='tight')
            print(f"Saved figure: {filepath}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        return fig

    def create_all_timespans_figure(
        self,
        model_name: str,
        save: bool = True,
        show: bool = False
    ) -> Optional[plt.Figure]:
        """
        Create a grouped bar chart showing token consumption across categories
        for all timespans (day, week, month).

        Args:
            model_name: Name of the model to visualize
            save: Whether to save the figure to a file
            show: Whether to display the figure

        Returns:
            matplotlib Figure object or None if no data
        """
        model_data = self.get_model_data(model_name)

        if not model_data:
            print(f"No data found for model: {model_name}")
            return None

        # Get all categories that have data
        all_categories = sorted(set(model_data.keys()))
        timespans = ["day", "week", "month"]

        if not all_categories:
            print(f"No category data for model: {model_name}")
            return None

        # Prepare data
        x = np.arange(len(all_categories))
        width = 0.25

        fig, ax = plt.subplots(figsize=(14, 7))

        # Create bars for each timespan
        timespan_colors = {"day": "#3498db", "week": "#2ecc71", "month": "#e74c3c"}

        for i, timespan in enumerate(timespans):
            values = [
                model_data.get(cat, {}).get(timespan, 0)
                for cat in all_categories
            ]
            offset = width * (i - 1)
            bars = ax.bar(
                x + offset, values, width,
                label=timespan.capitalize(),
                color=timespan_colors.get(timespan, "#333"),
                edgecolor='white', linewidth=0.5
            )

        # Customize the chart
        ax.set_xlabel('Category', fontsize=12, fontweight='bold')
        ax.set_ylabel('Token Consumption', fontsize=12, fontweight='bold')
        ax.set_title(
            f'Token Consumption by Category and Timespan: {model_name}',
            fontsize=14, fontweight='bold', pad=20
        )
        ax.set_xticks(x)
        ax.set_xticklabels(all_categories, rotation=45, ha='right')
        ax.legend(title="Timespan")

        # Add grid
        ax.yaxis.grid(True, linestyle='--', alpha=0.7)
        ax.set_axisbelow(True)

        # Format y-axis
        def format_y(value, pos):
            return format_token_count(int(value))
        ax.yaxis.set_major_formatter(plt.FuncFormatter(format_y))

        plt.tight_layout()

        if save:
            clean_name = re.sub(r'[^\w\-_]', '_', model_name)
            filename = f"{clean_name}_all_timespans.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.savefig(filepath, dpi=150, bbox_inches='tight')
            print(f"Saved figure: {filepath}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        return fig

    def create_category_comparison_figure(
        self,
        category: str = "all",
        timespan: str = "week",
        top_n: int = 20,
        save: bool = True,
        show: bool = False
    ) -> Optional[plt.Figure]:
        """
        Create a horizontal bar chart comparing top models in a category.

        Args:
            category: Category to compare
            timespan: Which timespan to use
            top_n: Number of top models to show
            save: Whether to save the figure
            show: Whether to display the figure

        Returns:
            matplotlib Figure object or None if no data
        """
        # Collect model data for this category and timespan
        model_tokens = []

        for model_name, model_data in self.processed_data.items():
            token_count = model_data.get(category, {}).get(timespan, 0)
            if token_count > 0:
                model_tokens.append((model_name, token_count))

        if not model_tokens:
            print(f"No data for category {category} in timespan {timespan}")
            return None

        # Sort by token count and take top N
        model_tokens.sort(key=lambda x: x[1], reverse=True)
        model_tokens = model_tokens[:top_n]

        models = [m[0] for m in model_tokens]
        tokens = [m[1] for m in model_tokens]

        # Create figure
        fig, ax = plt.subplots(figsize=(12, max(6, len(models) * 0.4)))

        # Create horizontal bar chart
        y_pos = np.arange(len(models))
        color = CATEGORY_COLORS.get(category, "#3498db")

        bars = ax.barh(y_pos, tokens, color=color, edgecolor='white', linewidth=0.5)

        # Add value labels
        for bar, token_count in zip(bars, tokens):
            width = bar.get_width()
            ax.annotate(
                format_token_count(token_count),
                xy=(width, bar.get_y() + bar.get_height() / 2),
                xytext=(3, 0),
                textcoords="offset points",
                ha='left', va='center',
                fontsize=9
            )

        ax.set_yticks(y_pos)
        ax.set_yticklabels(models)
        ax.invert_yaxis()  # Top model at top

        ax.set_xlabel('Token Consumption', fontsize=12, fontweight='bold')
        ax.set_title(
            f'Top {len(models)} Models in {category.title()}\n(Timespan: {timespan})',
            fontsize=14, fontweight='bold', pad=20
        )

        # Add grid
        ax.xaxis.grid(True, linestyle='--', alpha=0.7)
        ax.set_axisbelow(True)

        # Format x-axis
        def format_x(value, pos):
            return format_token_count(int(value))
        ax.xaxis.set_major_formatter(plt.FuncFormatter(format_x))

        plt.tight_layout()

        if save:
            clean_cat = re.sub(r'[^\w\-_]', '_', category)
            filename = f"category_{clean_cat}_{timespan}_top{top_n}.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.savefig(filepath, dpi=150, bbox_inches='tight')
            print(f"Saved figure: {filepath}")

        if show:
            plt.show()
        else:
            plt.close(fig)

        return fig

    def create_all_model_figures(self, timespan: str = "week"):
        """Create individual figures for all models."""
        models = self.get_all_models()
        print(f"\nCreating figures for {len(models)} models...")

        for model in models:
            self.create_model_figure(model, timespan=timespan, save=True, show=False)

        print(f"\nAll figures saved to {self.output_dir}/")

    def generate_summary_report(self) -> str:
        """Generate a text summary of the data."""
        report = []
        report.append("=" * 60)
        report.append("OpenRouter Rankings Summary Report")
        report.append("=" * 60)
        report.append(f"\nGenerated: {datetime.now().isoformat()}")
        report.append(f"Total models found: {len(self.processed_data)}")

        # Get category stats
        category_totals = defaultdict(lambda: defaultdict(int))
        for model_name, model_data in self.processed_data.items():
            for category, timespan_data in model_data.items():
                for timespan, tokens in timespan_data.items():
                    category_totals[category][timespan] += tokens

        report.append("\n--- Category Token Totals ---")
        for category in sorted(category_totals.keys()):
            report.append(f"\n{category.title()}:")
            for timespan in ["day", "week", "month"]:
                total = category_totals[category].get(timespan, 0)
                if total > 0:
                    report.append(f"  {timespan}: {format_token_count(total)}")

        report.append("\n" + "=" * 60)

        return "\n".join(report)


def main():
    """Main entry point for visualization."""
    import glob

    # Find the most recent data file
    data_files = glob.glob("data/rankings_*.json")

    if not data_files:
        print("No data files found in data/ directory.")
        print("Please run the scraper first: python scraper.py")

        # Create sample data for demonstration
        print("\nCreating sample data for demonstration...")
        create_sample_data()
        data_files = glob.glob("data/rankings_*.json")

    if data_files:
        # Use the most recent file
        latest_file = max(data_files, key=os.path.getmtime)
        print(f"Using data file: {latest_file}")

        visualizer = RankingsVisualizer(data_path=latest_file)

        # Print summary
        print(visualizer.generate_summary_report())

        # Create figures for all models
        models = visualizer.get_all_models()
        if models:
            print(f"\nFound {len(models)} models to visualize")
            visualizer.create_all_model_figures(timespan="week")

            # Create category comparison figures
            for category in ["all", "programming", "roleplay"]:
                visualizer.create_category_comparison_figure(
                    category=category, timespan="week", top_n=15
                )
        else:
            print("No processable model data found.")
    else:
        print("Could not create or find data files.")


def create_sample_data():
    """Create sample data for demonstration when scraping fails."""
    os.makedirs("data", exist_ok=True)

    # Sample data based on typical OpenRouter rankings
    sample_data = {
        "scrape_timestamp": datetime.now().isoformat(),
        "categories": {
            "all": {
                "day": {
                    "category": "all",
                    "timespan": "day",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "2.5B"},
                        {"model": "openai/gpt-4o", "tokens": "1.8B"},
                        {"model": "google/gemini-pro-1.5", "tokens": "1.2B"},
                        {"model": "meta-llama/llama-3.1-70b", "tokens": "800M"},
                        {"model": "mistralai/mistral-large", "tokens": "500M"},
                        {"model": "anthropic/claude-3-opus", "tokens": "450M"},
                        {"model": "deepseek/deepseek-chat", "tokens": "400M"},
                        {"model": "openai/gpt-4-turbo", "tokens": "350M"},
                        {"model": "google/gemini-flash-1.5", "tokens": "300M"},
                        {"model": "meta-llama/llama-3.1-8b", "tokens": "250M"},
                    ],
                    "success": True
                },
                "week": {
                    "category": "all",
                    "timespan": "week",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "15B"},
                        {"model": "openai/gpt-4o", "tokens": "12B"},
                        {"model": "google/gemini-pro-1.5", "tokens": "8B"},
                        {"model": "meta-llama/llama-3.1-70b", "tokens": "5B"},
                        {"model": "mistralai/mistral-large", "tokens": "3.5B"},
                        {"model": "anthropic/claude-3-opus", "tokens": "3B"},
                        {"model": "deepseek/deepseek-chat", "tokens": "2.8B"},
                        {"model": "openai/gpt-4-turbo", "tokens": "2.5B"},
                        {"model": "google/gemini-flash-1.5", "tokens": "2B"},
                        {"model": "meta-llama/llama-3.1-8b", "tokens": "1.8B"},
                    ],
                    "success": True
                },
                "month": {
                    "category": "all",
                    "timespan": "month",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "60B"},
                        {"model": "openai/gpt-4o", "tokens": "50B"},
                        {"model": "google/gemini-pro-1.5", "tokens": "35B"},
                        {"model": "meta-llama/llama-3.1-70b", "tokens": "22B"},
                        {"model": "mistralai/mistral-large", "tokens": "15B"},
                        {"model": "anthropic/claude-3-opus", "tokens": "12B"},
                        {"model": "deepseek/deepseek-chat", "tokens": "11B"},
                        {"model": "openai/gpt-4-turbo", "tokens": "10B"},
                        {"model": "google/gemini-flash-1.5", "tokens": "9B"},
                        {"model": "meta-llama/llama-3.1-8b", "tokens": "7B"},
                    ],
                    "success": True
                }
            },
            "programming": {
                "day": {
                    "category": "programming",
                    "timespan": "day",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "1.2B"},
                        {"model": "openai/gpt-4o", "tokens": "900M"},
                        {"model": "deepseek/deepseek-coder", "tokens": "600M"},
                        {"model": "google/gemini-pro-1.5", "tokens": "400M"},
                        {"model": "meta-llama/codellama-70b", "tokens": "300M"},
                    ],
                    "success": True
                },
                "week": {
                    "category": "programming",
                    "timespan": "week",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "8B"},
                        {"model": "openai/gpt-4o", "tokens": "6B"},
                        {"model": "deepseek/deepseek-coder", "tokens": "4B"},
                        {"model": "google/gemini-pro-1.5", "tokens": "2.8B"},
                        {"model": "meta-llama/codellama-70b", "tokens": "2B"},
                    ],
                    "success": True
                },
                "month": {
                    "category": "programming",
                    "timespan": "month",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "35B"},
                        {"model": "openai/gpt-4o", "tokens": "25B"},
                        {"model": "deepseek/deepseek-coder", "tokens": "18B"},
                        {"model": "google/gemini-pro-1.5", "tokens": "12B"},
                        {"model": "meta-llama/codellama-70b", "tokens": "8B"},
                    ],
                    "success": True
                }
            },
            "roleplay": {
                "day": {
                    "category": "roleplay",
                    "timespan": "day",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "400M"},
                        {"model": "openai/gpt-4o", "tokens": "350M"},
                        {"model": "gryphe/mythomax-l2-13b", "tokens": "300M"},
                        {"model": "nousresearch/hermes-3-llama-3.1-405b", "tokens": "200M"},
                        {"model": "nothingiisreal/mn-celeste-12b", "tokens": "150M"},
                    ],
                    "success": True
                },
                "week": {
                    "category": "roleplay",
                    "timespan": "week",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "2.5B"},
                        {"model": "openai/gpt-4o", "tokens": "2.2B"},
                        {"model": "gryphe/mythomax-l2-13b", "tokens": "2B"},
                        {"model": "nousresearch/hermes-3-llama-3.1-405b", "tokens": "1.5B"},
                        {"model": "nothingiisreal/mn-celeste-12b", "tokens": "1B"},
                    ],
                    "success": True
                },
                "month": {
                    "category": "roleplay",
                    "timespan": "month",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "10B"},
                        {"model": "openai/gpt-4o", "tokens": "9B"},
                        {"model": "gryphe/mythomax-l2-13b", "tokens": "8B"},
                        {"model": "nousresearch/hermes-3-llama-3.1-405b", "tokens": "6B"},
                        {"model": "nothingiisreal/mn-celeste-12b", "tokens": "4B"},
                    ],
                    "success": True
                }
            },
            "technology": {
                "day": {
                    "category": "technology",
                    "timespan": "day",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "300M"},
                        {"model": "openai/gpt-4o", "tokens": "280M"},
                        {"model": "google/gemini-pro-1.5", "tokens": "200M"},
                        {"model": "meta-llama/llama-3.1-70b", "tokens": "150M"},
                    ],
                    "success": True
                },
                "week": {
                    "category": "technology",
                    "timespan": "week",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "2B"},
                        {"model": "openai/gpt-4o", "tokens": "1.8B"},
                        {"model": "google/gemini-pro-1.5", "tokens": "1.4B"},
                        {"model": "meta-llama/llama-3.1-70b", "tokens": "1B"},
                    ],
                    "success": True
                },
                "month": {
                    "category": "technology",
                    "timespan": "month",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "8B"},
                        {"model": "openai/gpt-4o", "tokens": "7B"},
                        {"model": "google/gemini-pro-1.5", "tokens": "5.5B"},
                        {"model": "meta-llama/llama-3.1-70b", "tokens": "4B"},
                    ],
                    "success": True
                }
            },
            "science": {
                "week": {
                    "category": "science",
                    "timespan": "week",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "1.5B"},
                        {"model": "openai/gpt-4o", "tokens": "1.2B"},
                        {"model": "google/gemini-pro-1.5", "tokens": "900M"},
                    ],
                    "success": True
                }
            },
            "translation": {
                "week": {
                    "category": "translation",
                    "timespan": "week",
                    "timestamp": datetime.now().isoformat(),
                    "models": [
                        {"model": "anthropic/claude-3.5-sonnet", "tokens": "500M"},
                        {"model": "openai/gpt-4o", "tokens": "450M"},
                        {"model": "google/gemini-pro-1.5", "tokens": "400M"},
                    ],
                    "success": True
                }
            }
        }
    }

    # Save sample data
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f"data/rankings_{timestamp}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(sample_data, f, indent=2)

    print(f"Sample data saved to {output_file}")


if __name__ == "__main__":
    main()
