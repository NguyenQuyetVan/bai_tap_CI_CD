<?php

namespace Tests\Support\Stubs;

use App\Contracts\CourseResultProvider;

class CourseResultProviderStub implements CourseResultProvider
{
    /**
     * @param  array<int, int>|array<int, array<int, int>>  $passedCourses
     */
    public function __construct(
        private readonly array $passedCourses = [],
        private readonly bool $perStudentMap = false,
    ) {}

    /** @return array<int, int> */
    public function passedCourseIds(int $studentId): array
    {
        if ($this->perStudentMap) {
            return $this->passedCourses[$studentId] ?? [];
        }

        return $this->passedCourses;
    }
}
