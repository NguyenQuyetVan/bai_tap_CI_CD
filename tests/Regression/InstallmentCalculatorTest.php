<?php

namespace Tests\Regression;

use App\Services\InstallmentCalculator;
use InvalidArgumentException;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

class InstallmentCalculatorTest extends TestCase
{
    public static function validInstallmentCases(): array
    {
        return [
            'TC_FEE_11: bien duoi 1 dot thanh toan' => [
                1_350_000,
                1,
                [1_350_000],
            ],
            'TC_FEE_12: chia chan cho nhieu dot' => [
                1_200_000,
                3,
                [400_000, 400_000, 400_000],
            ],
            'TC_FEE_13: chia khong het du 1 dong cong vao dot dau' => [
                1_000_000,
                3,
                [333_334, 333_333, 333_333],
            ],
            'TC_FEE_14: chia khong het du 2 dong cong lan luot 2 dot dau' => [
                1_000_001,
                3,
                [333_334, 333_334, 333_333],
            ],
            'TC_FEE_15: bien tren 12 dot co phan du' => [
                1_350_005,
                12,
                [
                    112_501, 112_501, 112_501, 112_501, 112_501,
                    112_500, 112_500, 112_500, 112_500, 112_500, 112_500, 112_500,
                ],
            ],
            'TC_FEE_16: bien tong tien bang 0 chia nhieu dot' => [
                0,
                4,
                [0, 0, 0, 0],
            ],
        ];
    }

    #[DataProvider('validInstallmentCases')]
    public function test_chia_dot_hoc_phi_hop_le(int $total, int $parts, array $expected): void
    {
        $result = (new InstallmentCalculator)->split($total, $parts);

        $this->assertCount($parts, $result);
        $this->assertSame($expected, $result);
        $this->assertSame($total, array_sum($result));
    }

    public static function invalidInstallmentCases(): array
    {
        return [
            'TC_FEE_17: bien am tong tien -1' => [-1, 3],
            'TC_FEE_18: can bien duoi so dot bang 0' => [1_000_000, 0],
            'TC_FEE_19: mien am so dot bang -2' => [1_000_000, -2],
            'TC_FEE_20: can bien tren so dot bang 13' => [1_000_000, 13],
        ];
    }

    #[DataProvider('invalidInstallmentCases')]
    public function test_chia_dot_ngoai_mien_hop_le_nem_ngoai_le(int $total, int $parts): void
    {
        $this->expectException(InvalidArgumentException::class);

        (new InstallmentCalculator)->split($total, $parts);
    }
}
