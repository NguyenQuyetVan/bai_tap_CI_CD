<?php

namespace Tests\Regression;

use App\Services\PrerequisiteChecker;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

class PrerequisiteCheckerTest extends TestCase
{
    public static function prerequisiteCases(): array
    {
        return [
            'TC_UNIT_24: danh sach bat buoc rong khong co tien quyet' => [[], [], true, []],
            'TC_UNIT_25: da dat du tat ca hoc phan tien quyet' => [[101, 205], [101, 205, 310], true, []],
            'TC_UNIT_26: thieu mot hoc phan tien quyet' => [[101, 205], [101], false, [205]],
            'TC_UNIT_27: chua dat bat ky hoc phan tien quyet nao' => [[101, 205], [], false, [101, 205]],
            'TC_UNIT_28: ma bat buoc trung lap khi bi thieu chi xuat hien 1 lan' => [[101, 205, 101], [205], false, [101]],
            'TC_UNIT_29: ma trung lap trong ca required va passed khi da dat' => [[101, 101], [101, 101], true, []],
        ];
    }

    #[DataProvider('prerequisiteCases')]
    public function test_kiem_tra_hoc_phan_tien_quyet(
        array $required,
        array $passed,
        bool $expectedSatisfied,
        array $expectedMissing,
    ): void {
        $checker = new PrerequisiteChecker;

        $this->assertSame($expectedSatisfied, $checker->isSatisfied($required, $passed));
        $this->assertSame($expectedMissing, $checker->missingCourseIds($required, $passed));
    }
}
