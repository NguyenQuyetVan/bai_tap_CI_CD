<?php

namespace Tests\Regression;

use App\Services\TuitionCalculator;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

class TuitionCalculatorTest extends TestCase
{
    public static function tuitionCases(): array
    {
        return [
            'TC_FEE_01: tin chi thong thuong khong so du' => [4, 0, 1_800_000, 0, 1_800_000],
            'TC_FEE_02: tin chi thong thuong tru so du chan' => [4, 100_000, 1_800_000, 100_000, 1_700_000],
            'TC_FEE_03: so du le khong phai boi so 100000' => [4, 125_500, 1_800_000, 125_500, 1_674_500],
            'TC_FEE_04: bien 0 tin chi va 0 so du' => [0, 0, 0, 0, 0],
            'TC_FEE_05: bien duoi 1 tin chi' => [1, 0, 450_000, 0, 450_000],
            'TC_FEE_06: bien so du bang dung hoc phi co ban' => [2, 900_000, 900_000, 900_000, 0],
            'TC_FEE_07: so du lon hon hoc phi tong khong am' => [2, 1_200_000, 900_000, 1_200_000, 0],
            'TC_FEE_08: tin chi am duoc tinh la 0' => [-3, 0, 0, 0, 0],
            'TC_FEE_09: so du am duoc tinh la 0' => [3, -50_000, 1_350_000, 0, 1_350_000],
            'TC_FEE_10: ca tin chi va so du cung am' => [-2, -100_000, 0, 0, 0],
        ];
    }

    #[DataProvider('tuitionCases')]
    public function test_tinh_hoc_phi_theo_dac_ta(
        int $credits,
        int $creditBalance,
        int $expectedBase,
        int $expectedBalance,
        int $expectedTotal,
    ): void {
        $result = (new TuitionCalculator)->calculate($credits, $creditBalance);

        $this->assertSame($expectedBase, $result['base']);
        $this->assertSame($expectedBalance, $result['creditBalance']);
        $this->assertSame($expectedTotal, $result['total']);
    }

    public function test_tham_so_mac_dinh_khi_khong_truyen_so_du(): void
    {
        $result = (new TuitionCalculator)->calculate(3);

        $this->assertSame(1_350_000, $result['base']);
        $this->assertSame(0, $result['creditBalance']);
        $this->assertSame(1_350_000, $result['total']);
    }
}
