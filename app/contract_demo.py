from app.metric_contract import AVERAGE_ORDER_VALUE_CONTRACT


def main():
    contract = AVERAGE_ORDER_VALUE_CONTRACT

    print("Metric:", contract["metric"])
    print("Entity:", contract["entity"])
    print("Measure:", contract["measure"])

    print("\nNumerator:")
    print(contract["numerator"])

    print("\nDenominator:")
    print(contract["denominator"])

    print("\nGrain:", contract["grain"])


if __name__ == "__main__":
    main()