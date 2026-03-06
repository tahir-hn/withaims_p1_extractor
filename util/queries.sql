
insert into categorized_questions (exam_id,q_no )
select exam_id, q_no from qp_questions qq where exam_id like '4024%'
except
SELECT distinct sq.exam_id , sq.q_no from qp_sub_questions sq full join ms_items msi
                                                                        on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where (sq.marks != msi.marks or sq.q_id is null or msi.q_id is null) and sq.exam_id like '4024%'


UPDATE categorized_questions as cq
SET difficulty_level = 1
WHERE cq.difficulty_level is null


UPDATE categorized_questions as cq
SET category = 0
WHERE cq.category is null

------------------------------------------------



SELECT distinct sq.exam_id , sq.q_no from qp_sub_questions sq inner join ms_items msi
                                                                         on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where sq.marks = msi.marks and msi.exam_id like '50544%'


SELECT distinct exam_id , q_no from qp_sub_questions where  exam_id like '50704%'
except
SELECT distinct sq.exam_id , sq.q_no from qp_sub_questions sq inner join ms_items msi
                                                                         on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where sq.marks != msi.marks and sq.exam_id like '4024%'
union
SELECT distinct sq.exam_id , sq.q_no from qp_sub_questions sq left join ms_items msi
                                                                        on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where msi.q_id is null and sq.exam_id like '4024%'
union
SELECT distinct msi.exam_id , msi.q_no from qp_sub_questions sq right join ms_items msi
                                                                           on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where sq.q_id is null and msi.exam_id like '4024%'


select * from qp_questions qq inner join  ms_questions mq
                                          on qq.exam_id = mq.exam_id AND qq.q_no  = mq.q_no
where qq.exam_id like '50544%' and qq.maximum_marks  != qq.total_marks
and qq.total_marks  != mq.total_marks


select * from qp_questions qq inner join  ms_questions mq
                                          on qq.exam_id = mq.exam_id AND qq.q_no  = mq.q_no
where qq.exam_id like '50544%' and  (qq.maximum_marks  == qq.total_marks
or qq.total_marks  == mq.total_marks )

--------------

SELECT distinct sq.exam_id , sq.q_no from qp_sub_questions sq inner join ms_items msi
                                                                         on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where sq.marks != msi.marks and sq.exam_id like '4024%'
union
SELECT distinct sq.exam_id , sq.q_no from qp_sub_questions sq left join ms_items msi
                                                                        on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where msi.q_id is null and sq.exam_id like '4024%'
union
SELECT distinct msi.exam_id , msi.q_no, msi.q_id , msi.id  from qp_sub_questions sq right join ms_items msi
                                                                                               on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where sq.q_id is null and msi.exam_id like '4024%'
order by msi.exam_id , msi.q_no, msi.q_id



select * from valid_exam_questions


SELECT  max(SUBSTR(q_id, -1)), exam_id, q_id from ms_items mi   where  exam_id like '4024%'

    insert into valid_exam_questions (exam_id, q_no)
select exam_id, q_no from qp_questions qq where exam_id like '4024%'
except
SELECT distinct sq.exam_id , sq.q_no from qp_sub_questions sq full join ms_items msi
                                                                        on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where (sq.marks != msi.marks or sq.q_id is null or msi.q_id is null) and sq.exam_id like '4024%'

select *  from bbox b


select * from bbox  where  exam_id like '2024%' and 'index' > 0

select veq.exam_id , veq.q_no  FROM  valid_exam_questions veq  left join exam_questions eq on eq.exam_id = veq.exam_id AND eq.q_no  = veq.q_no
where eq.exam_id is null and veq.exam_id like '40242%'
    limit 10

insert into exam_questions (exam_id, q_no)
select exam_id ,q_no  FROM  valid_exam_questions

select * from qp_exams
select distinct veq.exam_id , veq.q_no  FROM  valid_exam_questions veq  left join exam_questions eq on eq.exam_id = veq.exam_id AND eq.q_no  = veq.q_no where  eq.category  is null

select category, count(*) from exam_questions eq where exam_id like '4024122%' group by category
