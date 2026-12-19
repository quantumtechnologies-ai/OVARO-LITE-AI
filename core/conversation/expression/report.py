"""python -m core.conversation.expression.report"""
from .library import LIBRARY, REQUIRED_MINIMUMS


def main() -> None:
    print(f"{'category':<12}{'slots':>6}{'fragments':>11}{'raw combos':>12}{'required':>10}")
    required_total = 0
    for cat, pool in LIBRARY.items():
        need = REQUIRED_MINIMUMS.get(cat)
        if need:
            required_total += pool.combinations
        print(f"{cat.value:<12}{len(pool.slots):>6}{pool.fragments:>11}"
              f"{pool.combinations:>12}{(need or '-'):>10}")
    all_total = sum(p.combinations for p in LIBRARY.values())
    frags = sum(p.fragments for p in LIBRARY.values())
    print(f"\nRequired six categories: {required_total} raw combinations")
    print(f"All categories:          {all_total} raw combinations")
    print(f"Hand-written fragments:  {frags}")
    print("Raw = product of slot sizes. They differ in wording, not meaning;"
          " perceived variety is far lower.")


if __name__ == "__main__":
    main()
