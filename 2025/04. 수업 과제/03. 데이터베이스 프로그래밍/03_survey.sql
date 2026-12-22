-- 설문 응답 제출: 보기 검사 함수와, 하루에 한 번만 받는 프로시저 (MySQL 8)
CREATE DATABASE IF NOT EXISTS survey_practice;
USE survey_practice;
DROP TABLE IF EXISTS answer_log, question, survey;

CREATE TABLE survey   (survey_id INT AUTO_INCREMENT PRIMARY KEY, title VARCHAR(100) NOT NULL);
CREATE TABLE question (question_id INT AUTO_INCREMENT PRIMARY KEY, survey_id INT NOT NULL, question VARCHAR(200) NOT NULL,
                       FOREIGN KEY (survey_id) REFERENCES survey (survey_id));
CREATE TABLE answer_log (
  log_id INT AUTO_INCREMENT PRIMARY KEY, survey_id INT NOT NULL, question_id INT NOT NULL,
  user_name VARCHAR(50) NOT NULL, choice CHAR(1) NOT NULL, answered_at DATE NOT NULL,
  FOREIGN KEY (question_id) REFERENCES question (question_id));

DELIMITER $$

DROP FUNCTION IF EXISTS fn_is_valid_choice $$
CREATE FUNCTION fn_is_valid_choice(p_choice CHAR(1)) RETURNS TINYINT DETERMINISTIC
BEGIN
  RETURN IF(p_choice IN ('A', 'B', 'C', 'D'), 1, 0);
END $$

DROP PROCEDURE IF EXISTS sp_submit_answer $$
CREATE PROCEDURE sp_submit_answer(IN p_survey_id INT, IN p_question_id INT, IN p_user_name VARCHAR(50), IN p_choice CHAR(1))
proc: BEGIN
  DECLARE v_count INT;

  -- 문항이 있는지는 설문 번호와 함께 본다. 다른 설문의 문항 번호를 넣어도 걸러진다
  SELECT COUNT(*) INTO v_count FROM question WHERE question_id = p_question_id AND survey_id = p_survey_id;
  IF v_count = 0 THEN SELECT '실패: 존재하지 않는 문항입니다.' AS msg; LEAVE proc; END IF;

  IF fn_is_valid_choice(p_choice) = 0 THEN SELECT '실패: 잘못된 보기입니다.' AS msg; LEAVE proc; END IF;

  SELECT COUNT(*) INTO v_count FROM answer_log
  WHERE question_id = p_question_id AND user_name = p_user_name AND answered_at = CURDATE();
  IF v_count > 0 THEN SELECT '실패: 오늘 이미 응답한 문항입니다.' AS msg; LEAVE proc; END IF;

  INSERT INTO answer_log (survey_id, question_id, user_name, choice, answered_at)
  VALUES (p_survey_id, p_question_id, p_user_name, p_choice, CURDATE());
  SELECT '성공: 응답이 저장되었습니다.' AS msg;
END proc $$

DELIMITER ;

-- 설문마다 문항별 응답 수. 응답이 없는 문항도 0으로 나오게 LEFT JOIN 을 쓴다
SELECT s.title, q.question, COUNT(a.log_id) AS answers
FROM survey s
JOIN question q ON q.survey_id = s.survey_id
LEFT JOIN answer_log a ON a.question_id = q.question_id
GROUP BY s.survey_id, s.title, q.question_id, q.question
ORDER BY s.survey_id, q.question_id;
