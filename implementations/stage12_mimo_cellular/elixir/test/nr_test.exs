defmodule NrTest do
  use ExUnit.Case, async: true

  @users [
    [kind: :embb, snr_db: 20],
    [kind: :embb, snr_db: 12],
    [kind: :urllc, snr_db: 10],
    [kind: :urllc, snr_db: 15]
  ]

  test "numerology halves the slot when it doubles the spacing" do
    assert Nr.numerology(0) == {15, 1.0, 106}
    assert Nr.numerology(2) == {60, 0.25, 24}
  end

  test "URLLC is served first and all blocks are used" do
    reports = [{:embb, 500.0, 1.0, 0}, {:urllc, 100.0, 1.0, 250}]
    grants = Nr.allocate(reports, 51)
    assert grants[1] == 3
    assert grants[0] == 48
  end

  test "equal eMBB users share a slot" do
    reports = [{:embb, 500.0, 1.0, 0}, {:embb, 500.0, 1.0, 0}]
    assert Nr.allocate(reports, 24) == %{0 => 12, 1 => 12}
  end

  test "shorter slots cut URLLC latency" do
    [mu0, mu1, mu2] = Enum.map(0..2, &Nr.run(@users, numerology: &1))
    assert mu0.urllc_mean_ms > mu1.urllc_mean_ms
    assert mu1.urllc_mean_ms > mu2.urllc_mean_ms
    assert mu0.urllc_packets >= 190
    assert mu0.embb_bps > 0
  end

  test "without URLLC users there are no packets" do
    assert Nr.run([[kind: :embb, snr_db: 10]], duration_ms: 20).urllc_mean_ms == nil
  end
end
