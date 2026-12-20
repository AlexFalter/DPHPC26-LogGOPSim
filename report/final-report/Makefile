# Course template Makefile, switched to pdflatex for the TikZ figures.
all: course_report.pdf

course_report.pdf: course_report.tex course_report.bib $(wildcard fig-*.tex)
	pdflatex -interaction=nonstopmode course_report
	bibtex course_report
	pdflatex -interaction=nonstopmode course_report
	pdflatex -interaction=nonstopmode course_report

clean:
	rm -f *.bbl *.blg *.aux *.log *.out *~ *.bak

.PHONY: all clean
