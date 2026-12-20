import { LINK_BAD, linkParams } from "@/src/report/linkParams";
import { toast } from "@/src/ui/Toast";

jest.mock("@/src/ui/Toast", () => ({ toast: jest.fn() }));

describe("REQ-1143 a hand-typed report link", () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());
  test("a good filter part opens with it, no line", () => {
    expect(linkParams('{"date_from":"2026-11-29","limit":100,"x":true}')).toEqual({ date_from: "2026-11-29", limit: 100, x: true });
    expect(linkParams(undefined)).toEqual({});
    jest.runAllTimers();
    expect(toast).not.toHaveBeenCalled();
  });
  test.each(["date_from=2026-11-29", "{bad", "[1,2]", '"text"', "null", '{"a":{"b":1}}', "{\"a\":[1]}"])("%s → default filters + the line", (p) => {
    (toast as jest.Mock).mockClear();
    expect(linkParams(p)).toEqual({});
    jest.runAllTimers();
    expect(toast).toHaveBeenCalledWith(LINK_BAD);
  });
});
