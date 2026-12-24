<?php

namespace Tests\Regression;

use App\Services\ScheduleConflictChecker;
use InvalidArgumentException;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

class ScheduleConflictCheckerTest extends TestCase
{
    public static function scheduleCases(): array
    {
        $existing = [['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00']];

        return [
            'TC_UNIT_11: danh sach lop hien co rong' => [
                [],
                ['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00'],
                false,
            ],
            'TC_UNIT_12: khac ngay trong tuan cung khung gio' => [
                $existing,
                ['weekday' => 3, 'start_time' => '08:00', 'end_time' => '10:00'],
                false,
            ],
            'TC_UNIT_13: cung ngay nhung cach xa nhau' => [
                $existing,
                ['weekday' => 2, 'start_time' => '13:00', 'end_time' => '15:00'],
                false,
            ],
            'TC_UNIT_14: tiep giap sau lop truoc ket thuc dung luc lop sau bat dau' => [
                $existing,
                ['weekday' => 2, 'start_time' => '10:00', 'end_time' => '12:00'],
                false,
            ],
            'TC_UNIT_15: tiep giap truoc lop moi ket thuc dung luc lop cu bat dau' => [
                $existing,
                ['weekday' => 2, 'start_time' => '06:00', 'end_time' => '08:00'],
                false,
            ],
            'TC_UNIT_16: giao mot phan phia sau' => [
                $existing,
                ['weekday' => 2, 'start_time' => '09:00', 'end_time' => '11:00'],
                true,
            ],
            'TC_UNIT_17: giao mot phan phia truoc' => [
                $existing,
                ['weekday' => 2, 'start_time' => '07:00', 'end_time' => '08:30'],
                true,
            ],
            'TC_UNIT_18: lop moi nam hoan toan ben trong lop hien co' => [
                [['weekday' => 2, 'start_time' => '08:00', 'end_time' => '11:00']],
                ['weekday' => 2, 'start_time' => '08:30', 'end_time' => '10:00'],
                true,
            ],
            'TC_UNIT_19: lop moi bao trum hoan toan lop hien co' => [
                [['weekday' => 2, 'start_time' => '08:30', 'end_time' => '09:30']],
                ['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00'],
                true,
            ],
            'TC_UNIT_20: dinh dang HH:mm:ss tiep giap khong trung' => [
                [['weekday' => 4, 'start_time' => '08:00:00', 'end_time' => '10:00:00']],
                ['weekday' => 4, 'start_time' => '10:00:00', 'end_time' => '12:00:00'],
                false,
            ],
        ];
    }

    #[DataProvider('scheduleCases')]
    public function test_kiem_tra_trung_lich_hoc(array $existing, array $candidate, bool $expected): void
    {
        $this->assertSame($expected, (new ScheduleConflictChecker)->hasConflict($existing, $candidate));
    }

    public static function invalidScheduleCases(): array
    {
        $validExisting = [['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00']];

        return [
            'TC_UNIT_21: gio ket thuc bang gio bat dau' => [
                $validExisting,
                ['weekday' => 2, 'start_time' => '08:00', 'end_time' => '08:00'],
            ],
            'TC_UNIT_22: gio ket thuc nho hon gio bat dau' => [
                $validExisting,
                ['weekday' => 2, 'start_time' => '10:00', 'end_time' => '08:00'],
            ],
            'TC_UNIT_23a: sai dinh dang gio 25:00' => [
                $validExisting,
                ['weekday' => 2, 'start_time' => '25:00', 'end_time' => '26:00'],
            ],
            'TC_UNIT_23b: sai dinh dang thieu so 0 dau 8:00' => [
                $validExisting,
                ['weekday' => 2, 'start_time' => '8:00', 'end_time' => '10:00'],
            ],
            'TC_UNIT_23c: lich da dang ky chua khoang thoi gian nguoc' => [
                [['weekday' => 2, 'start_time' => '11:00', 'end_time' => '09:00']],
                ['weekday' => 2, 'start_time' => '13:00', 'end_time' => '15:00'],
            ],
        ];
    }

    #[DataProvider('invalidScheduleCases')]
    public function test_thoi_gian_khong_hop_le_nem_ngoai_le(array $existing, array $candidate): void
    {
        $this->expectException(InvalidArgumentException::class);

        (new ScheduleConflictChecker)->hasConflict($existing, $candidate);
    }
}
