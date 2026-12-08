from services.mongo_service import db

jobs_collection = db['jobs']


def get_dashboard_summary(user_id):
    user_id = str(user_id)

    total_jobs = jobs_collection.count_documents(
        {'user_id': user_id}
    )
    
    interviewing = jobs_collection.count_documents(
        {
            'user_id': user_id,
            'status': 'interviewing'
        }
    )
    
    offers = jobs_collection.count_documents(
        {
            'user_id': user_id,
            'status': 'offer'
        }
    )
    
    rejected = jobs_collection.count_documents({
        'user_id': user_id,
        'status': 'rejected'
    })
    
    summary = {
        'total_jobs': total_jobs,
        'interviewing': interviewing,
        'offers': offers,
        'rejected': rejected
    }

    return summary


def get_status_distribution(user_id):
    user_id = str(user_id)
    pipeline = [
        {'$match': {'user_id': user_id}},
        {'$group': {'_id': '$status', 'count': {'$sum': 1}}}
    ]
    
    results = list(
        jobs_collection.aggregate(pipeline)
    )
    
    formatted = []
    
    for item in results:
        formatted.append({
            'status': item['_id'],
            'count': item['count']
        })
    
    return formatted


def get_recent_applications(user_id):
    user_id = str(user_id)
    jobs = list(
        jobs_collection.find(
            {'user_id': user_id},
            {'_id': 1, 'title': 1, 'company': 1, 'status': 1},
        ).sort('created_at', -1).limit(5)
    )
    
    formatted = []
    
    for job in jobs:
        formatted.append({
            'id': str(job['_id']),
            'title': job['title'],
            'company': job['company'],
            'status': job['status'],
        })
        
    return formatted    