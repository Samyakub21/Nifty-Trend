from __future__ import annotations

import math

class PointFigureEngine:
    """
    Implements a Point & Figure chart engine.
    Tracks price movements and plots 'X' (up) or 'O' (down) boxes
    based on a defined box size and reversal threshold.

    The chart is initialized with an 'X' column upon the first price update.
    Subsequent price updates either extend the current column, or trigger
    a reversal to a new column if the price moves against the current trend
    by the specified reversal amount.
    """

    def __init__(self, box_size: float, reversal: int):
        """
        Initializes the PointFigureEngine.

        Args:
            box_size: The value in premium points that constitutes one box. Must be positive.
            reversal: The number of boxes moving against the current trend required to trigger a reversal. Must be a positive integer.
        """
        if not isinstance(box_size, (int, float)) or box_size <= 0:
            raise ValueError("Box size must be a positive number.")
        if not isinstance(reversal, int) or reversal <= 0:
            raise ValueError("Reversal must be a positive integer.")

        self.box_size = box_size
        self.reversal = reversal
        self.chart: list[list[tuple[float, str]]] = []
        self.current_column_idx: int = -1
        self._current_direction: str | None = None  # 'X' for up, 'O' for down
        self.last_plotted_price: float | None = None

    def _round_to_box(self, price: float, direction: str) -> float:
        """
        Rounds the initial price to the nearest box multiple based on the direction.
        For 'X' (up), rounds up. For 'O' (down), rounds down.
        This ensures the first box is correctly aligned on the grid.
        """
        if direction == 'X':
            return math.ceil(price / self.box_size) * self.box_size
        elif direction == 'O':
            return math.floor(price / self.box_size) * self.box_size
        return price # Should not be reached with valid direction

    def update(self, premium: float):
        """
        Updates the Point & Figure chart with a new premium price.

        Args:
            premium: The latest premium price to process.
        """
        if self._current_direction is None:
            # First price point initializes the chart with an 'X' column
            self.chart.append([])
            self.current_column_idx = 0
            self._current_direction = 'X'
            # The first plotted price is the input price, rounded to the nearest box multiple
            # This ensures subsequent boxes are aligned to the grid.
            self.last_plotted_price = self._round_to_box(premium, 'X')
            self.chart[self.current_column_idx].append((self.last_plotted_price, 'X'))
            return

        price_diff = premium - self.last_plotted_price
        num_boxes_moved = int(abs(price_diff) / self.box_size)

        if self._current_direction == 'X':
            if price_diff >= self.box_size:
                # Continue upward trend: plot new 'X' boxes
                for _ in range(num_boxes_moved):
                    self.last_plotted_price += self.box_size
                    self.chart[self.current_column_idx].append((self.last_plotted_price, 'X'))
            elif price_diff <= -self.box_size:
                # Potential reversal downward: check if enough boxes for reversal
                if num_boxes_moved >= self.reversal:
                    # Reversal confirmed: start new 'O' column
                    self.current_column_idx += 1
                    self.chart.append([])
                    self._current_direction = 'O'
                    
                    # Start plotting 'O's from one box below the last 'X'
                    # Then plot the number of boxes that caused the reversal.
                    start_plot_price = self.last_plotted_price - self.box_size
                    for i in range(num_boxes_moved):
                        current_plot_price = start_plot_price - (i * self.box_size)
                        # Ensure we don't plot beyond the actual new premium
                        if current_plot_price < premium:
                            break
                        self.chart[self.current_column_idx].append((current_plot_price, 'O'))
                        self.last_plotted_price = current_plot_price # Update last plotted price
        
        elif self._current_direction == 'O':
            if price_diff <= -self.box_size:
                # Continue downward trend: plot new 'O' boxes
                for _ in range(num_boxes_moved):
                    self.last_plotted_price -= self.box_size
                    self.chart[self.current_column_idx].append((self.last_plotted_price, 'O'))
            elif price_diff >= self.box_size:
                # Potential reversal upward: check if enough boxes for reversal
                if num_boxes_moved >= self.reversal:
                    # Reversal confirmed: start new 'X' column
                    self.current_column_idx += 1
                    self.chart.append([])
                    self._current_direction = 'X'
                    
                    # Start plotting 'X's from one box above the last 'O'
                    # Then plot the number of boxes that caused the reversal.
                    start_plot_price = self.last_plotted_price + self.box_size
                    for i in range(num_boxes_moved):
                        current_plot_price = start_plot_price + (i * self.box_size)
                        # Ensure we don't plot beyond the actual new premium
                        if current_plot_price > premium:
                            break
                        self.chart[self.current_column_idx].append((current_plot_price, 'X'))
                        self.last_plotted_price = current_plot_price # Update last plotted price

    def as_grid(self) -> list[dict]:
        """
        Returns the current Point & Figure chart as a list of column summaries.
        Each column is a dictionary with 'direction', 'startBox', and 'endBox'.
        Example: [{"direction": "X", "startBox": 100, "endBox": 105}]
        """
        grid_summary = []
        for column in self.chart:
            if column: # Ensure column is not empty
                direction = column[0][1] # 'X' or 'O'
                start_box = column[0][0] # Price of the first box in the column
                end_box = column[-1][0] # Price of the last box in the column
                grid_summary.append({
                    "direction": direction,
                    "startBox": start_box,
                    "endBox": end_box
                })
        return grid_summary

    @property
    def current_direction(self) -> str | None:
        """
        Returns the current trend direction ('X' for up, 'O' for down),
        or None if the chart is not yet initialized.
        """
        return self._current_direction

    @property
    def last_mark(self) -> str | None:
        """
        Returns the mark ('X' or 'O') of the last plotted box in the
        current column, or None if the chart is empty.
        """
        if self.chart and self.current_column_idx >= 0 and self.chart[self.current_column_idx]:
            return self.chart[self.current_column_idx][-1][1]
        return None
