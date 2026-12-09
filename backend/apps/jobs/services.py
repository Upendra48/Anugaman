import datetime


from bson import ObjectId

from services.mongo_service import db

jobs_collection = db['jobs']
columns_collection = db['columns']
boards_collection = db['boards']


def validate_column_ownership(column_id, user_id):
    
    column = columns_collection.find_one(
        {
            '_id': ObjectId(column_id)
            
        }
    )
    
    if not column:
        return None
    
    board = boards_collection.find_one({
        '_id': ObjectId(column['board_id']),
        'user_id': str(user_id)
    })
    
    if not board:
        return None
    
    return column


def create_job(data, user_id, resume_pdf=None):
    
    column = validate_column_ownership(data['column_id'], user_id)
    
    if not column:
        return None, 'Column not found or access denied'
    
    last_job = jobs_collection.find_one({
        'column_id': data['column_id']
    },
        projection={'order': 1},
        sort=[('order', -1)]
    )  
    
    next_order = 100
    
    if last_job:
        next_order = last_job['order'] + 100
        
        
    job = {
        'title': data['title'],
        'company': data['company'],
        'location': data.get('location'),
        'salary': data.get('salary'),
        'description': data.get('description'),
        'status': column['name'].lower(),
        'column_id': data['column_id'],
        'board_id': column['board_id'],
        'user_id': str(user_id),
        'order': next_order,
        'created_at': datetime.datetime.utcnow(),
        'has_resume': resume_pdf is not None,
    } 
    if resume_pdf is not None:
        job['resume_pdf'] = resume_pdf
    
    result = jobs_collection.insert_one(job)
    job['_id'] = result.inserted_id 

    return format_job(job)


def format_job(job):
    return {
        '_id': str(job['_id']),
        'title': job['title'],
        'company': job['company'],
        'location': job.get('location'),
        'salary': job.get('salary'),
        'description': job.get('description'),
        'status': job['status'],
        'column_id': job['column_id'],
        'board_id': job['board_id'],
        'order': job['order'],
        'has_resume': bool(job.get('has_resume', 'resume_pdf' in job)),
    }
    
    
def get_job(job_id, user_id):
    
    
    job = jobs_collection.find_one({
        '_id': ObjectId(job_id),
        'user_id': str(user_id)
    }, {'resume_pdf': 0})
    
    if not job:
        return None
    
    return format_job(job)


def get_job_resume(job_id, user_id):
    job = jobs_collection.find_one(
        {
            '_id': ObjectId(job_id),
            'user_id': str(user_id),
            'has_resume': True,
        },
        {'resume_pdf': 1},
    )
    if not job:
        return None
    return job.get('resume_pdf')


# Get jobs with pagination, search and status filter
def get_jobs(user_id, page = 1, limit =10, search = None, status_filter = None):
    
    query ={
        'user_id': str(user_id)
    }
    
    if search:
        query['$or'] = [
            {'title': {'$regex': search, '$options': 'i'}},
            {'company': {'$regex': search, '$options': 'i'}}
        ]
        
    if status_filter:
        query['status'] = status_filter    
        
    skip = (page - 1) * limit
    
    jobs = list(
        jobs_collection.find(query, {'resume_pdf': 0})
        .sort('created_at', -1)
        .skip(skip)
        .limit(limit)
    )    
    
    total = jobs_collection.count_documents(query)
    
    formatted_jobs = []
    
    for job in jobs:
        formatted_jobs.append(format_job(job))
        
    return {
        'jobs': formatted_jobs,
        'pagination': {
            'page': page,
            'limit': limit,
            'total': total,
            'pages': (total + limit - 1) // limit
        }
    }    

def update_job(job_id, data, user_id, resume_pdf=None, remove_resume=False):
    
    job = jobs_collection.find_one({
        '_id': ObjectId(job_id),
        'user_id': str(user_id)
    }, {'resume_pdf': 0})
    
    if not job:
        return None, 'Job not found or access denied'
    
    update_data = {
        'title': data.get('title', job['title']),
        'company': data.get('company', job['company']),
        'location': (data.get('location') or None)
            if 'location' in data else job.get('location'),
        'salary': (data.get('salary') or None)
            if 'salary' in data else job.get('salary'),
        'description': (data.get('description') or None)
            if 'description' in data else job.get('description'),
    }  
    update_operations = {'$set': update_data}
    if resume_pdf is not None:
        update_data['has_resume'] = True
        update_data['resume_pdf'] = resume_pdf
    elif remove_resume:
        update_data['has_resume'] = False
        update_operations['$unset'] = {'resume_pdf': ''}

    job_filter = {
        '_id': ObjectId(job_id),
        'user_id': str(user_id),
    }
    jobs_collection.update_one(job_filter, update_operations)

    updated_job = jobs_collection.find_one(
        job_filter,
        {'resume_pdf': 0}
    )
    
    return format_job(updated_job)


def delete_job(job_id, user_id):
    job = jobs_collection.find_one({
        '_id': ObjectId(job_id),
        'user_id': str(user_id)
    }, {'_id': 1})
    
    if not job:
        return False, 'Job not found or access denied'
    
    jobs_collection.delete_one({'_id': ObjectId(job_id)})

    return True, 'Job deleted successfully'


# Move Job logic
def move_job(job_id, target_column_id, new_order, user_id):
    
    job = jobs_collection.find_one(
        {
            '_id': ObjectId(job_id),
            'user_id': str(user_id)
        },
        {'resume_pdf': 0}
    )    
    
    if not job:
        return None, 'Job not found or access denied'
    
    column = validate_column_ownership(target_column_id, user_id)
    
    if not column:
        return None, 'Target column not found or access denied'
    
    jobs_collection.update_one(
        {
            '_id': ObjectId(job_id)
        
        },
        {
            '$set': {
                'column_id': target_column_id,
                'status': column['name'].lower(),
                'order': new_order
            }
        }
    )

    updated_job = jobs_collection.find_one(
        {
            '_id': ObjectId(job_id)
        },
        {'resume_pdf': 0}
    )
    
    return format_job(updated_job)