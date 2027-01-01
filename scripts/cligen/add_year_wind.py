"""Adds new year of zeros to the wind file."""

import sys
from pathlib import Path

import click
import pandas as pd
from pyiem.database import get_sqlalchemy_conn, sql_helper
from pyiem.util import logger
from tqdm import tqdm

LOG = logger()


def workflow(progress: tqdm, year: int):
    """Process a given date."""
    hourly = "  ".join(["0.0" for _ in range(24)])
    mxdir = 0
    for row in progress:
        fn = (
            Path("/i/0/wind") / f"{row.gid:06.0f}"[:3] / f"{row.gid:06.0f}.win"
        )
        if not fn.is_file():
            # Ensure we don't see this in a cron job, not useful.
            if not progress.disable:
                progress.write(f"Missing {fn}, skipping")
            continue
        newfn = fn.with_name(fn.name + ".new")
        with open(newfn, "w", encoding="ascii") as fh:
            current = fn.read_text()
            fh.write(current)
            # Ensure current ended with a newline
            if not current.endswith("\n"):
                fh.write("\n")
            for dt in pd.date_range(f"{year}/01/01", f"{year}/12/31"):
                fh.write(
                    f" {dt:%-2d} {dt:%-2m} {dt:%Y} {mxdir:5.1f} {hourly}\n"
                )
        # Replace the old file with the new one
        newfn.replace(fn)


@click.command()
@click.option("--year", type=int, required=True, help="New Year")
def main(year: int):
    """Go Main Go."""
    # Get all the gids from IEMRE
    with get_sqlalchemy_conn("iemre") as conn:
        giddf = pd.read_sql(
            sql_helper("select gid, gridx, gridy from iemre_grid"),
            conn,
            index_col=None,
        )
    LOG.info("Found %s IEMRE gids", len(giddf.index))
    progress = tqdm(
        giddf.itertuples(),
        total=len(giddf.index),
        disable=not sys.stdout.isatty(),
    )
    workflow(progress, year)


if __name__ == "__main__":
    main()
