"""Regenerate every report figure from results/tables/summary.csv and results/raw/."""

from pfih.visualization.figures import make_all

if __name__ == "__main__":
    for path in make_all():
        print(path)
