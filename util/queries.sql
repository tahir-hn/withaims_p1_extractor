
insert into valid_exam_questions (exam_id, q_no)
select exam_id, q_no from qp_questions qq where exam_id like '4024%'
except
SELECT distinct sq.exam_id , sq.q_no from qp_sub_questions sq full join ms_items msi
                                                                        on sq.exam_id = msi.exam_id AND sq.q_id  = msi.q_id
where (sq.marks != msi.marks or sq.q_id is null or msi.q_id is null) and sq.exam_id like '4024%'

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