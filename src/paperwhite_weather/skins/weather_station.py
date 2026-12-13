"""Weather-station skin: dense; every value the data model carries."""

from __future__ import annotations

from datetime import datetime, timedelta
import random
from typing import ClassVar

from PIL import Image

from paperwhite_weather.config import Settings
from paperwhite_weather.models import WeatherSnapshot
from paperwhite_weather.quotes import QUOTES
from paperwhite_weather.skins.base import BLACK, DARK_GRAY, LIGHT_GRAY
from paperwhite_weather.skins.common import Canvas

_FORECAST_DAYS = 4


class WeatherStationSkin:
    """Clock, current conditions, every metric as a glyph (UV and the moon included), the
    sun arc, and the forecast."""

    name: ClassVar[str] = "weather-station"

    def compose(
        self, snapshot: WeatherSnapshot, settings: Settings, now: datetime, size: tuple[int, int]
    ) -> Image.Image:
        """See :meth:`paperwhite_weather.skins.base.Skin.compose`."""
        c = Canvas(size, snapshot, settings, now)
        m = c.margin
        w = c.content_width

        # Date shares the footer baseline; no clock in the header.
        c.text(
            (m, c.height - m),
            c.date_line(),
            "regular",
            28,
            fill=DARK_GRAY,
            anchor="ld",
            max_width=w * 0.48,
        )
        y = m + c.px(105)
        if c.landscape:
            y -= c.px(150)

        if c.landscape:
            gutter = c.px(50)
            left_w = round((w - gutter) * 0.5)
            right_x = m + left_w + gutter
            right_w = c.width - m - right_x
            self._current(c, m, y, left_w)
            gy = c.metrics_strip(
                (right_x, y + c.px(10), right_x + right_w, y + c.px(300)), extras=True
            )
            chart_top = self._current_height(c, y) + c.px(20)
            quote_rule_y = chart_top + c.px(55)
            ay = self._precipitation_chart(
                c, (m, chart_top, m + left_w, y + c.px(605))
            )
            c.rule(right_x, quote_rule_y, right_w, LIGHT_GRAY, 1)
            self._quote_panel(
                c,
                (right_x, quote_rule_y + c.px(14), right_x + right_w, ay - c.px(10)),
            )
            y2 = max(ay, gy) + c.px(30)
            y2 = c.rule(m, y2, w, LIGHT_GRAY, 2) + c.px(16)
            self._forecast(c, m, y2, w)
        else:
            self._current(c, m, y, w)
            y = self._current_height(c, y) + c.px(20)
            y = c.metrics_strip((m, y, c.width - m, y + c.px(300)), extras=True) + c.px(30)
            y = self._precipitation_chart(
    		c, (m, y, c.width - m, y + c.px(270))
	    ) + c.px(30)
            y = c.rule(m, y, w, LIGHT_GRAY, 2) + c.px(16)
            self._forecast(c, m, y, w)
        c.footer()
        return c.image

    def _precipitation_chart(
        self, c: Canvas, box: tuple[float, float, float, float]
    ) -> int:
        """Draw 12 hourly precipitation probabilities with two-hour labels."""
        left, top, right, bottom = (round(v) for v in box)

        hours = sorted(c.snapshot.hourly, key=lambda item: item.time)
        start = c.now.astimezone(c.tz).replace(minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=12)

        readings = [
            item for item in hours
            if start <= item.time.astimezone(c.tz) < end
        ][:12]

        if not readings:
            return bottom

        # Chart title.
        self._chart_title(c, left, top, right)

        title_height = c.px(55)
        label_height = c.px(45)
        chart_top = top + title_height
        chart_bottom = bottom - label_height
        chart_height = max(c.px(20), chart_bottom - chart_top)

        count = 12
        slot_width = (right - left) / count
        bar_width = max(c.px(5), round(slot_width * 0.55))

        # Horizontal reference lines, drawn behind the bars.
        baseline = chart_bottom
        for percentage in (25, 50, 75, 100):
            grid_y = round(baseline - chart_height * percentage / 100)
            c.draw.line(
                [(left, grid_y), (right, grid_y)],
                fill=LIGHT_GRAY,
                width=max(1, c.px(1)),
            )

        # Baseline and hourly bars.
        c.draw.line(
            [(left, baseline), (right, baseline)],
            fill=LIGHT_GRAY,
            width=c.px(2),
        )

        for i in range(count):
            x_center = left + slot_width * (i + 0.5)
            if i < len(readings):
                probability = readings[i].precipitation_probability
                if probability is not None:
                    bar_height = chart_height * probability / 100
                    color = DARK_GRAY if probability >= 50 else LIGHT_GRAY
                    c.draw.rectangle(
                        (
                            round(x_center - bar_width / 2),
                            round(baseline - bar_height),
                            round(x_center + bar_width / 2),
                            baseline,
                        ),
                        fill=color,
                    )

        # Time labels at two-hour increments, including the right endpoint.
        for hour in range(0, 13, 2):
            x = left + (right - left) * hour / 12
            label = "Now" if hour == 0 else f"+{hour}h"
            anchor = "la" if hour == 0 else ("ra" if hour == 12 else "ma")
            c.text(
                (round(x), bottom - c.px(8)),
                label,
                "regular",
                26,
                fill=DARK_GRAY,
                anchor=anchor,
            )

        return bottom

    def _quote_panel(
        self, c: Canvas, box: tuple[float, float, float, float]
    ) -> None:
        """Draw one quote selected consistently for the local calendar day."""
        left, top, right, bottom = box
        if bottom <= top:
            return

        local_date = c.now.astimezone(c.tz).date()
        quote = random.Random(local_date.toordinal()).choice(QUOTES)

        size = 36
        max_width = right - left - c.px(32)
        words = quote.split()
        lines: list[str] = []
        current = ""

        for word in words:
            candidate = f"{current} {word}".strip()
            if current and c.text_width(candidate, "regular", size) > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)

        line_height = c.px(48)
        total_height = line_height * len(lines)
        y = (top + bottom - total_height) / 2
        center_x = (left + right) / 2

        for line in lines:
            c.text(
                (center_x, y),
                line,
                "regular",
                size,
                fill=DARK_GRAY,
                anchor="ma",
                max_width=max_width,
            )
            y += line_height

    def _chart_title(self, c: Canvas, left: int, top: int, right: int) -> None:
        c.text(
            (left, top),
            "PRECIPITATION",
            "bold",
            32,
            fill=DARK_GRAY,
            anchor="la",
        )
    # Blocks

    def _current(self, c: Canvas, x: int, y: int, width: int) -> None:
        icon = c.px(200)
        c.icon(c.snapshot.current.condition, (x, y, x + icon, y + icon), night=c.night)
        tx = x + icon + c.px(30)
        temp = c.temperature(c.snapshot.current.temperature)
        c.text(
            (tx, y - c.px(16)), temp, "bold", 170, anchor="la", max_width=width - icon - c.px(30)
        )
        c.text(
            (tx, y + c.px(150)),
            c.condition_label(c.snapshot.current.condition),
            "regular",
            44,
            anchor="la",
            max_width=width - icon - c.px(30),
        )

    def _current_height(self, c: Canvas, y: int) -> int:
        return y + c.px(215)

    def _forecast(self, c: Canvas, x: int, y: int, width: int) -> None:
        """Today and the next days as temperature bars on one scale, down to the footer."""
        days = c.snapshot.daily[: _FORECAST_DAYS + 1]
        c.temperature_bars((x, y, x + width, c.height - c.margin - c.px(50)), days)
