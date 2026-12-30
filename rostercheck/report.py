from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

env = Environment(loader=FileSystemLoader(Path(__file__).parent / "templates"),
                  autoescape=select_autoescape(["html"]))


def render(result, park, revision, roster_name, map_name, accent="#21635e"):
    from rostercheck.branding import validate_accent

    accent = validate_accent(accent)
    return env.get_template("report.html").render(result=result, park=park, revision=revision,
                                                 roster_name=roster_name, map_name=map_name, accent=accent)
