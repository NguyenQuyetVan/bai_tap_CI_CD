<?php

namespace Tests\Integration;

use App\Services\CreditLoadPolicy;
use App\Services\PrerequisiteChecker;
use App\Services\RegistrationEligibilityService;
use App\Services\ScheduleConflictChecker;
use PHPUnit\Framework\TestCase;
use Tests\Support\Stubs\CourseResultProviderStub;

class RegistrationEligibilityServiceTest extends TestCase
{
    private function makeService(array $passedCourseIds): RegistrationEligibilityService
    {
        return new RegistrationEligibilityService(
            new CreditLoadPolicy,
            new ScheduleConflictChecker,
            new PrerequisiteChecker,
            new CourseResultProviderStub($passedCourseIds),
        );
    }

    public function test_TC_UNIT_30_du_dieu_kien_dang_ky_khi_stub_da_dat_du_tien_quyet(): void
    {
        $service = $this->makeService([101, 102]);
        $registered = [['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00']];
        $candidate = ['weekday' => 3, 'start_time' => '08:00', 'end_time' => '10:00'];

        $result = $service->evaluate(1, 15, 3, $registered, $candidate, [101]);

        $this->assertTrue($result['allowed']);
        $this->assertNull($result['code']);
        $this->assertSame(18, $result['details']['total_credits']);
    }

    public function test_TC_UNIT_31_tu_choi_khi_stub_con_thieu_hoc_phan_tien_quyet(): void
    {
        $service = $this->makeService([101]);
        $registered = [['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00']];
        $candidate = ['weekday' => 3, 'start_time' => '08:00', 'end_time' => '10:00'];

        $result = $service->evaluate(1, 15, 3, $registered, $candidate, [101, 205]);

        $this->assertFalse($result['allowed']);
        $this->assertSame('REG_PREREQUISITE', $result['code']);
        $this->assertSame([205], $result['details']['missing_course_ids']);
    }

    public function test_TC_UNIT_32_tu_choi_khi_trung_lich_hoc(): void
    {
        $service = $this->makeService([101]);
        $registered = [['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00']];
        $candidate = ['weekday' => 2, 'start_time' => '09:00', 'end_time' => '11:00'];

        $result = $service->evaluate(1, 15, 3, $registered, $candidate, [101]);

        $this->assertFalse($result['allowed']);
        $this->assertSame('REG_SCHEDULE_CONFLICT', $result['code']);
    }

    public function test_TC_UNIT_33_tu_choi_khi_vuot_gioi_han_30_tin_chi(): void
    {
        $service = $this->makeService([101]);
        $registered = [['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00']];
        $candidate = ['weekday' => 3, 'start_time' => '13:00', 'end_time' => '15:00'];

        $result = $service->evaluate(1, 28, 4, $registered, $candidate, [101]);

        $this->assertFalse($result['allowed']);
        $this->assertSame('REG_CREDIT_LIMIT', $result['code']);
    }

    public function test_TC_UNIT_34_tu_choi_khi_dau_vao_tin_chi_khong_hop_le(): void
    {
        $service = $this->makeService([101]);
        $candidate = ['weekday' => 3, 'start_time' => '13:00', 'end_time' => '15:00'];

        $result = $service->evaluate(1, 12, 0, [], $candidate, [101]);

        $this->assertFalse($result['allowed']);
        $this->assertSame('REG_CREDIT_INPUT', $result['code']);
    }

    public function test_TC_UNIT_35_kiem_tra_thu_tu_uu_tien_tin_chi_truoc_trung_lich_va_tien_quyet(): void
    {
        $service = $this->makeService([]);
        $registered = [['weekday' => 2, 'start_time' => '08:00', 'end_time' => '10:00']];
        $candidate = ['weekday' => 2, 'start_time' => '09:00', 'end_time' => '11:00'];

        $result = $service->evaluate(1, 28, 5, $registered, $candidate, [101]);

        $this->assertFalse($result['allowed']);
        $this->assertSame('REG_CREDIT_LIMIT', $result['code']);
    }
}
