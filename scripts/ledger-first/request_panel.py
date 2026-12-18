"""Apply the shared reader, coverage and mock rubric pipeline to request arms."""

from partial_panel import main
from request_trial import ARMS

if __name__ == "__main__":
    main(ARMS)
