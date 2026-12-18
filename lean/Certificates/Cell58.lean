import Mathlib.Tactic

namespace Cell58.C0

-- Alkahest positivity certificate (sos, degree 2)
-- 0 <= A^2*s^2 + -2*A*B*c*s + B^2*c^2  for all real A, B, c, s

theorem alkahest_sos_identity (A : ℝ) (B : ℝ) (c : ℝ) (s : ℝ) :
    ((A : ℝ) ^ (2 : ℕ) * (s : ℝ) ^ (2 : ℕ) + (-2 : ℝ) * (A : ℝ) * (B : ℝ) * (c : ℝ) * (s : ℝ) + (B : ℝ) ^ (2 : ℕ) * (c : ℝ) ^ (2 : ℕ)) = (((-1 : ℝ) * (A : ℝ) * (s : ℝ) + (B : ℝ) * (c : ℝ)) ^ (2 : ℕ)) := by
  ring

theorem alkahest_nonneg (A : ℝ) (B : ℝ) (c : ℝ) (s : ℝ) :
    (0 : ℝ) ≤ ((A : ℝ) ^ (2 : ℕ) * (s : ℝ) ^ (2 : ℕ) + (-2 : ℝ) * (A : ℝ) * (B : ℝ) * (c : ℝ) * (s : ℝ) + (B : ℝ) ^ (2 : ℕ) * (c : ℝ) ^ (2 : ℕ)) := by
  rw [alkahest_sos_identity]
  positivity

end Cell58.C0

namespace Cell58.C1

-- Alkahest positivity certificate (putinar, degree 1)
-- 0 <= -1*C + 529921/1000000 and 0 <= C^2 + S^2 + -1 and 0 <= -1*C^2 + -1*S^2 + 1  ==>  0 <= -16/25*C^2 + -36/25*C + -16/25*S^2 + 36/25

theorem alkahest_positivstellensatz_identity (C : ℝ) (S : ℝ) :
    (((-16 : ℝ) / (25 : ℝ)) * (C : ℝ) ^ (2 : ℕ) + ((-36 : ℝ) / (25 : ℝ)) * (C : ℝ) + ((-16 : ℝ) / (25 : ℝ)) * (S : ℝ) ^ (2 : ℕ) + ((36 : ℝ) / (25 : ℝ))) = (((230711 : ℝ) / (344547400 : ℝ)) * ((4 : ℝ) * (S : ℝ) + (1 : ℝ)) ^ (2 : ℕ) + ((230711 : ℝ) / (344547400 : ℝ)) * ((-4 : ℝ) * (S : ℝ) + (1 : ℝ)) ^ (2 : ℕ) + ((230711 : ℝ) / (43068425 : ℝ)) * ((-2 : ℝ) * (C : ℝ) + (3 : ℝ)) ^ (2 : ℕ) + ((2370000 : ℝ) / (1722737 : ℝ)) * ((-1 : ℝ) * (C : ℝ) + ((529921 : ℝ) / (1000000 : ℝ))) * ((1 : ℝ)) ^ (2 : ℕ) + ((28486636 : ℝ) / (43068425 : ℝ)) * ((-1 : ℝ) * (C : ℝ) ^ (2 : ℕ) + (-1 : ℝ) * (S : ℝ) ^ (2 : ℕ) + (1 : ℝ)) * ((1 : ℝ)) ^ (2 : ℕ)) := by
  ring

theorem alkahest_nonneg (C : ℝ) (S : ℝ) (hg0 : (0 : ℝ) ≤ ((-1 : ℝ) * (C : ℝ) + ((529921 : ℝ) / (1000000 : ℝ)))) (_hg1 : (0 : ℝ) ≤ ((C : ℝ) ^ (2 : ℕ) + (S : ℝ) ^ (2 : ℕ) + (-1 : ℝ))) (hg2 : (0 : ℝ) ≤ ((-1 : ℝ) * (C : ℝ) ^ (2 : ℕ) + (-1 : ℝ) * (S : ℝ) ^ (2 : ℕ) + (1 : ℝ))) :
    (0 : ℝ) ≤ (((-16 : ℝ) / (25 : ℝ)) * (C : ℝ) ^ (2 : ℕ) + ((-36 : ℝ) / (25 : ℝ)) * (C : ℝ) + ((-16 : ℝ) / (25 : ℝ)) * (S : ℝ) ^ (2 : ℕ) + ((36 : ℝ) / (25 : ℝ))) := by
  rw [alkahest_positivstellensatz_identity]
  nlinarith [mul_nonneg hg0 (sq_nonneg ((1 : ℝ))), mul_nonneg hg2 (sq_nonneg ((1 : ℝ))), sq_nonneg ((-2 : ℝ) * (C : ℝ) + (3 : ℝ)), sq_nonneg ((-4 : ℝ) * (S : ℝ) + (1 : ℝ)), sq_nonneg ((4 : ℝ) * (S : ℝ) + (1 : ℝ))]

end Cell58.C1
