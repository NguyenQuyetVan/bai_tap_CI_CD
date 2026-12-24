<?php

namespace Tests\Regression;

use App\Services\CreditLoadPolicy;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

class CreditLoadPolicyTest extends TestCase
{
    public static function creditCases(): array
    {
        return [
            'TC_UNIT_01: dang ky thong thuong hop le' => [12, 3, true, null, 15],
            'TC_UNIT_02: bien duoi 0 tin chi hien tai them 1 tin chi' => [0, 1, true, null, 1],
            'TC_UNIT_03: can bien tren tong 29 tin chi' => [26, 3, true, null, 29],
            'TC_UNIT_04: bien tren hop le tong dung 30 tin chi' => [27, 3, true, null, 30],
            'TC_UNIT_05: can bien vuot gioi han tong 31 tin chi' => [28, 3, false, 'REG_CREDIT_LIMIT', 31],
            'TC_UNIT_06: vuot xa gioi han 33 tin chi' => [28, 5, false, 'REG_CREDIT_LIMIT', 33],
            'TC_UNIT_07: bien loi tin chi hien tai am -1' => [-1, 3, false, 'REG_CREDIT_INPUT', 2],
            'TC_UNIT_08: bien loi tin chi muon them bang 0' => [10, 0, false, 'REG_CREDIT_INPUT', 10],
            'TC_UNIT_09: mien loi tin chi muon them am -2' => [10, -2, false, 'REG_CREDIT_INPUT', 8],
            'TC_UNIT_10: dau vao am nhung tong vuot 30 van bao loi input' => [-5, 40, false, 'REG_CREDIT_INPUT', 35],
        ];
    }

    #[DataProvider('creditCases')]
    public function test_danh_gia_gioi_han_tin_chi(
        int $current,
        int $requested,
        bool $expectedAllowed,
        ?string $expectedCode,
        int $expectedTotal,
    ): void {
        $result = (new CreditLoadPolicy)->evaluate($current, $requested);

        $this->assertSame($expectedAllowed, $result['allowed']);
        $this->assertSame($expectedCode, $result['code']);
        $this->assertSame($current, $result['current_credits']);
        $this->assertSame($requested, $result['requested_credits']);
        $this->assertSame($expectedTotal, $result['total_credits']);
        $this->assertSame(30, $result['max_credits']);
    }
}
