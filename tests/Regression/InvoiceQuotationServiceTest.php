<?php

namespace Tests\Regression;

use App\Services\InstallmentCalculator;
use App\Services\InvoiceQuotationService;
use App\Services\TuitionCalculator;
use InvalidArgumentException;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

class InvoiceQuotationServiceTest extends TestCase
{
    private function makeService(): InvoiceQuotationService
    {
        return new InvoiceQuotationService(
            new TuitionCalculator,
            new InstallmentCalculator,
        );
    }

    public static function quotationCases(): array
    {
        return [
            'TC_FEE_21: mac dinh 1 dot khong so du' => [
                6,
                0,
                1,
                2_700_000,
                0,
                2_700_000,
                [2_700_000],
            ],
            'TC_FEE_22: tich hop so du le va chia 3 dot co du' => [
                5,
                125_000,
                3,
                2_250_000,
                125_000,
                2_125_000,
                [708_334, 708_333, 708_333],
            ],
            'TC_FEE_23: so du vuot hoc phi chia nhieu dot' => [
                2,
                1_500_000,
                3,
                900_000,
                1_500_000,
                0,
                [0, 0, 0],
            ],
            'TC_FEE_24: tin chi va so du am chia 2 dot' => [
                -4,
                -100_000,
                2,
                0,
                0,
                0,
                [0, 0],
            ],
        ];
    }

    #[DataProvider('quotationCases')]
    public function test_bao_gia_hoc_phi_tich_hop(
        int $credits,
        int $creditBalance,
        int $numberOfInstallments,
        int $expectedBase,
        int $expectedBalance,
        int $expectedTotal,
        array $expectedInstallments,
    ): void {
        $result = $this->makeService()->quote($credits, $creditBalance, $numberOfInstallments);

        $this->assertSame($expectedBase, $result['base']);
        $this->assertSame($expectedBalance, $result['creditBalance']);
        $this->assertSame($expectedTotal, $result['total']);
        $this->assertSame($expectedInstallments, $result['installments']);
        $this->assertSame($result['total'], array_sum($result['installments']));
    }

    public function test_TC_FEE_25_bao_gia_nem_ngoai_le_khi_so_dot_khong_hop_le(): void
    {
        $this->expectException(InvalidArgumentException::class);

        $this->makeService()->quote(4, 0, 13);
    }
}
