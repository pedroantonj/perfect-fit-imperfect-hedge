"""Write the one-page summary, docs/one_page.pdf. Requires: pip install reportlab."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate

SECTIONS = [
    ("Question", ["Does a model that fits option prices well also hedge well?"]),
    ("Method", [
        "I study the seller of a European call who rebalances a delta hedge at discrete dates, on "
        "<b>simulated</b> data. In a Heston world (9 moneyness-maturity cells, 5 to 160 rebalances, "
        "5000 paths) I compare the Black-Scholes delta, the Heston delta, the minimum-variance delta, "
        "a delta-vega hedge with a second option, and a Heston delta with wrong parameters. A jump "
        "world (Bates) tests a plain Heston model calibrated to option prices. The primary metric is "
        "the RMSE of the discounted hedging P&amp;L divided by the premium (lower is better). The main "
        "hypotheses were written before the runs (self-reported, no external timestamp). A second implementation reproduced the Heston-world cell "
        "counts below (delta-vega reduction 26% to 58%); jumps and costs were not rechecked."]),
    ("Main result", [
        "At 40 rebalances and without costs, delta-vega lowered the error against minimum-variance by "
        "<b>28% to 58% in 9 of 9 cells</b>, and minimum-variance beat the plain Heston delta in 9 of 9. "
        "In an exploratory stress test the advantage depends on cheap option trading: at a 5% option "
        "cost, delta-vega beats the best stock-only hedge in only 3 of 9 cells."]),
    ("Negative results", [
        "The hypothesis that wrong parameters hedge worse was not supported: the wrong-parameter delta "
        "was significantly worse in 2 cells and significantly better in 7.",
        "With jumps (exploratory), a Heston model with a close fit (implied-volatility RMSE 0.41 "
        "points) gave a delta worse than Black-Scholes in 8 of 9 cells; so did the true model's delta, "
        "so calibration error alone does not explain it."]),
    ("Limitations", [
        "Simulated data with illustrative parameters, one main parameter set and one jump "
        "specification. The hedger observes the variance, which is latent in practice. A first run "
        "was invalidated by a numerical defect (deviations are logged). A side study on 54 Deribit BTC "
        "calls established no hedging difference. Nothing here is evidence about profitability."]),
]


def main():
    styles = getSampleStyleSheet()
    body, head = styles["BodyText"], styles["Heading3"]
    body.fontSize, body.leading = 10.5, 14.5
    story = [Paragraph("Perfect Fit, Imperfect Hedge", styles["Title"]),
             Paragraph("Model misspecification and delta hedging · pedroanton · "
                       "github.com/pedroantonj/perfect-fit-imperfect-hedge", body)]
    for title, paragraphs in SECTIONS:
        story.append(Paragraph(title, head))
        story += [Paragraph(text, body) for text in paragraphs]
    SimpleDocTemplate("docs/one_page.pdf", pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                      topMargin=16 * mm, bottomMargin=16 * mm,
                      title="Perfect Fit, Imperfect Hedge", author="pedroanton").build(story)


if __name__ == "__main__":
    main()
