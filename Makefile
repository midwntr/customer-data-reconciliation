.PHONY: test demo run clean

test:
	python3 -m unittest discover -s tests -v

demo:
	python3 -m customer_recon.cli demo

run:
	python3 -m customer_recon.cli run --crm data/crm.csv --billing data/billing.csv --out out

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf demo_out out
